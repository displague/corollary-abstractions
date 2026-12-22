"""A replaceable reader for proposed name, unit and capacity addresses."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from concepts import LIMIT
from object_reader import SEEDS, encode as encode_words
from object_roles import Complete, Reading, Report
from object_veto import Guarded

ARMS = ("ordered", "pooled")
SLOTS = ("name", "unit", "capacity")
DIRECTORY = Path(__file__).parent / "results" / "intro-readers"


def encode(tokens, vocab):
    ids, suffix = encode_words(tokens, vocab)
    counts = Counter(tokens)
    repeated = [int(counts[w] > 1) for w in tokens]
    return ids, suffix, repeated + [0]*(LIMIT-len(tokens))


class Reader(nn.Module):
    def __init__(self, arm, vocab):
        super().__init__()
        self.arm, self.vocab = arm, vocab
        self.emb = nn.Embedding(len(vocab)+3, 32, padding_idx=0)
        if arm == "ordered":
            self.context = nn.GRU(34, 48, batch_first=True, bidirectional=True)
        else:
            self.local = nn.Sequential(nn.Linear(34, 256), nn.Tanh(), nn.Linear(256, 96), nn.Tanh())
        self.intent = nn.Sequential(nn.Linear(192, 48), nn.Tanh(), nn.Linear(48, 1))
        self.links = nn.Sequential(nn.Linear(96, 48), nn.Tanh(), nn.Linear(48, 3))

    def forward(self, ids, suffix, repeated):
        features = torch.stack((suffix, repeated), dim=-1).float()
        x = torch.cat((self.emb(ids), features), dim=-1)
        h = self.context(x)[0] if self.arm == "ordered" else self.local(x)
        pad = ids.eq(0).unsqueeze(-1)
        pool = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                          h.masked_fill(pad, 0).sum(1) / (~pad).sum(1)), -1)
        return self.intent(pool).squeeze(-1), self.links(h).masked_fill(pad, -1e4)

    @torch.inference_mode()
    def classify(self, turn):
        values = encode(turn.tokens, self.vocab)
        score, links = self(*[torch.tensor([v]) for v in values])
        confidence = float(score.sigmoid().item())
        if confidence < .95:
            return None
        probs, indices = links[0].softmax(0).max(0)
        if probs.min() < .65 or len(set(indices.tolist())) != len(SLOTS):
            return Reading("clarify", ())
        tags = ["none"] * len(turn.tokens)
        for i, slot in zip(indices.tolist(), SLOTS, strict=True):
            tags[i] = slot
        return Reading("define", tuple(tags))


def load(directory, arm, seed):
    d = torch.load(directory/f"{arm}-{seed}.pt", weights_only=True, map_location="cpu")
    if (d["version"], d["slots"], d["arm"], d["seed"]) != (1, SLOTS, arm, seed):
        raise ValueError("Unexpected introduction checkpoint")
    model = Reader(arm, d["vocab"])
    model.load_state_dict(d["state"])
    return model.eval()


def decision(votes, required):
    """Disagreement about what was defined cannot provide new facts."""
    positives = [v for v in votes if v is not None]
    if len(positives) <= len(votes)//2:
        return Reading("pass", ())
    reading, count = Counter(positives).most_common(1)[0]
    return reading if count >= required else Reading("clarify", ())


class Introductions:
    def __init__(self, inventory, models, *, unanimous=True):
        self.inventory, self.models = inventory, models
        self.required = len(models) if unanimous else len(models)//2 + 1

    def classify(self, turn):
        if isinstance(turn, Report):
            return self.inventory.classify(turn)
        return decision([m.classify(turn) for m in self.models], self.required)


def reader(root, arm, *, unanimous=True, replay=False):
    directory = root/("intro-replay" if replay else DIRECTORY.name)
    models = [load(directory, arm, seed) for seed in SEEDS]
    return Introductions(Complete(Guarded(root/"object-readers")), models, unanimous=unanimous)
