"""Propose scope, attribution and word addresses. No persistent state in the reader."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from object_reader import SEEDS, encode as words
from owned import ACTS, SCOPES, SOURCES, Reading

DIRECTORY = Path(__file__).parent/"results"/"owner-readers"
ARMS = ("folded", "cased", "replay")
ROLES = ("name", "unit", "number", "owner", "speaker")
CLASSES = (None,) + tuple((act, scope, source)
                          for act in ACTS for scope in SCOPES for source in SOURCES
                          if not (act in ("correct", "ask") and source == "attributed"))


def encode(turn, vocab):
    ids, suffix = words(turn.tokens, vocab)
    return ids, suffix, list(map(int, turn.capitals)) + [0]*(len(ids)-len(turn.tokens))


class Reader(nn.Module):
    def __init__(self, vocab, arm):
        super().__init__()
        self.vocab, self.arm = vocab, arm
        self.emb = nn.Embedding(len(vocab)+3, 32, padding_idx=0)
        self.gru = nn.GRU(34, 48, bidirectional=True, batch_first=True)
        self.intent = nn.Sequential(nn.Linear(192, 64), nn.Tanh(), nn.Linear(64, len(CLASSES)))
        self.pointer = nn.Sequential(nn.Linear(96, 48), nn.Tanh(), nn.Linear(48, len(ROLES)))

    def forward(self, ids, suffix, caps):
        if self.arm == "folded":
            caps = torch.zeros_like(caps)
        features = torch.stack((suffix, caps), dim=-1).float()
        h = self.gru(torch.cat((self.emb(ids), features), -1))[0]
        pad = ids.eq(0).unsqueeze(-1)
        pool = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                          h.masked_fill(pad, 0).sum(1) / (~pad).sum(1)), -1)
        return self.intent(pool), self.pointer(h).masked_fill(pad, -1e4)

    @torch.inference_mode()
    def classify(self, turn):
        values = encode(turn, self.vocab)
        intent, pointers = self(*[torch.tensor([v]) for v in values])
        if not torch.isfinite(intent).all() or not torch.isfinite(pointers).all():
            return None
        score, idx = intent[0].softmax(0).max(0)
        label = CLASSES[idx.item()]
        if score < .80:
            return None
        if label is None:
            return "other"
        act, scope, source = label
        required = (True, True, act != "ask", scope == "individual", source == "attributed")
        prob, pos = pointers[0].softmax(0).max(0)
        if any(use and p < .60 for use, p in zip(required, prob.tolist(), strict=True)):
            return None
        indices = [i if use else -1 for i, use in zip(pos.tolist(), required, strict=True)]
        return Reading(*label, *indices)


def load(directory, arm, seed):
    d = torch.load(directory/f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (d["version"], d["arm"], d["seed"], d["roles"], d["classes"]) != (1, arm, seed, ROLES, CLASSES):
        raise ValueError("Unexpected owner checkpoint")
    net = Reader(d["vocab"], arm)
    net.load_state_dict(d["state"])
    return net.eval()


class Panel:
    def __init__(self, models):
        self.models = models

    def classify(self, turn):
        votes = [m.classify(turn) for m in self.models]
        return self.decide(votes)

    def decide(self, votes):
        reading, n = Counter(votes).most_common(1)[0]
        if reading == "other" and n != len(votes):
            return None
        return reading if 2*n > len(votes) else None


def register(registry, root, *, default="cased"):
    if default not in ARMS:
        raise ValueError("Unknown owner reader")
    for arm in sorted(ARMS, key=lambda k: k != default):
        registry.register("owners", 1, arm, lambda arm=arm: Panel(
            [load(root/DIRECTORY.name, arm, seed) for seed in SEEDS]))
