"""Propose a word equivalence and locate its two words. No session state."""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

from object_reader import SEEDS, encode as words
from report_vocabulary import ACTIONS, Lesson

DIRECTORY = Path(__file__).parent/"results"/"lesson-readers"


def encode(turn, vocab):
    ids, suffix = words(turn.tokens, vocab)
    caps = [int(b) for b in turn.capitals] + [0]*(len(ids)-len(turn.capitals))
    return tuple(ids), tuple(suffix), tuple(caps)


class Reader(nn.Module):
    def __init__(self, vocab, familiar):
        super().__init__()
        self.vocab = vocab
        self.familiar = frozenset(familiar)
        self.embedding = nn.Embedding(len(vocab)+3, 24, padding_idx=0)
        self.gru = nn.GRU(26, 36, bidirectional=True, batch_first=True)
        self.stance = nn.Sequential(nn.Linear(144, 40), nn.Tanh(), nn.Linear(40, len(ACTIONS)))
        self.address = nn.Linear(72, 2)

    def forward(self, ids, suffix, caps):
        features = torch.stack((suffix, caps), dim=-1).float()
        x = torch.cat((self.embedding(ids), features), -1)
        hidden = self.gru(x)[0]
        mask = ids.eq(0).unsqueeze(-1)
        pooled = torch.cat((hidden.masked_fill(mask, -1e4).amax(1),
                            hidden.masked_fill(mask, 0).sum(1)/(~mask).sum(1)), -1)
        return self.stance(pooled), self.address(hidden).masked_fill(mask, -1e4)

    @torch.inference_mode()
    def classify(self, turn):
        logits, positions = self(*[torch.tensor([v]) for v in encode(turn, self.vocab)])
        if not torch.isfinite(logits).all() or not torch.isfinite(positions).all():
            return None
        prob, idx = logits[0].softmax(0).max(0)
        act = ACTIONS[idx.item()]
        if prob < .90:
            return None
        if act != "teach":
            return Lesson(act)
        conf, links = positions[0].softmax(0).max(0)
        if conf.min() < .75:
            return None
        return Lesson(act, *links.tolist())


def load(directory, seed):
    d = torch.load(directory/f"lesson-{seed}.pt", map_location="cpu", weights_only=True)
    if (d["version"], d["seed"], d["actions"]) != (1, seed, ACTIONS):
        raise ValueError("Invalid lesson checkpoint")
    model = Reader(d["vocab"], d["familiar"])
    model.load_state_dict(d["state"])
    return model.eval()


class Panel:
    def __init__(self, models):
        self.models = models
        self.familiar = models[0].familiar
        if any(net.familiar != self.familiar for net in models):
            raise ValueError("Inconsistent external vocabularies")

    def classify(self, turn):
        votes = [net.classify(turn) for net in self.models]
        vote, n = Counter(votes).most_common(1)[0]
        if vote and vote.act == "teach":
            return vote if n == len(votes) else None
        return vote if 2*n > len(votes) else None


def register(registry, root):
    registry.register("report_vocabulary", 1, "lessons",
                      lambda: Panel([load(root/DIRECTORY.name, s) for s in SEEDS]))
