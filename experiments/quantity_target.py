"""Offline proposal for what a quantity describes, with no authority to write a fact."""

from collections import Counter
from dataclasses import replace
from pathlib import Path

import torch
from torch import nn

from concepts import LIMIT
from owned import NoteReading, Reading, _addressed
from owner_reader import SEEDS
from relation_types import NUMERALS

DIRECTORY = Path(__file__).parent/"results"/"target-readers"
ARMS = ("sorted", "plain", "matched")
LABELS = ("capacity", "contents", "deny", "uncertain", "assume", "report")
THRESHOLD = .80


def encode(tokens, vocab, arm):
    """No positions from a reference reading. Padding is always on the right."""
    if not 0 < len(tokens) <= LIMIT or arm not in ARMS:
        raise ValueError("Invalid target input")
    ids = [2 if w.isdecimal() or w in NUMERALS else vocab.get(w, 1) for w in tokens]
    if arm == "sorted":
        ids.sort()
    return tuple(ids+[0]*(LIMIT-len(ids)))


class Reader(nn.Module):
    def __init__(self, vocab, arm):
        super().__init__()
        if arm not in ARMS:
            raise ValueError("Unexpected target reader")
        self.vocab, self.arm = vocab, arm
        self.words = nn.Embedding(len(vocab)+3, 32, padding_idx=0)
        self.gru = nn.GRU(32, 40, bidirectional=True, batch_first=True)
        self.intent = nn.Sequential(nn.Linear(160, 48), nn.Tanh(), nn.Linear(48, len(LABELS)))

    def forward(self, ids):
        h = self.gru(self.words(ids))[0]
        pad = ids.eq(0).unsqueeze(-1)
        features = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                              h.masked_fill(pad, 0).sum(1)/(~pad).sum(1).clamp_min(1)), -1)
        return self.intent(features)

    @torch.inference_mode()
    def classify(self, turn):
        logits = self(torch.tensor([encode(turn.tokens, self.vocab, self.arm)]))
        if (not isinstance(logits, torch.Tensor) or logits.shape != (1, len(LABELS))
                or not logits.is_floating_point() or not torch.isfinite(logits).all()):
            raise ValueError("Invalid target scores")
        prob, i = logits[0].softmax(0).max(0)
        if prob >= THRESHOLD:
            return LABELS[i.item()]


def load(directory, arm, seed):
    d = torch.load(directory/f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (d["version"], d["arm"], d["seed"], d["labels"]) != (1, arm, seed, LABELS):
        raise ValueError("Unexpected target checkpoint")
    vocab = d["vocab"]
    if (not isinstance(vocab, dict) or not vocab or
            any(type(k) is not str or type(v) is not int for k, v in vocab.items()) or
            sorted(vocab.values()) != list(range(3, len(vocab)+3))):
        raise ValueError("Invalid target vocabulary")
    model = Reader(vocab, arm)
    model.load_state_dict(d["state"])
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite target parameters")
    return model.eval()


def majority(choices):
    if not choices or any(v is not None and (type(v) is not str or v not in LABELS) for v in choices):
        return None
    value, count = Counter(choices).most_common(1)[0]
    return value if count*2 > len(choices) else None


class Panel:
    def __init__(self, models):
        self.models = tuple(models)

    def classify(self, turn):
        return majority([m.classify(turn) for m in self.models])


class Refine:
    """Keep the original role addresses. Positive permissions can only be removed."""

    def __init__(self, owner, target):
        self.owner, self.target = owner, target

    def classify(self, turn):
        p = self.owner.classify(turn)
        if (not isinstance(p, Reading) or p.source != "direct" or p.scope != "individual"
                or p.act not in ("assert", "correct", "deny", "uncertain")):
            return p
        # Other owner policies can attach dispute or clarification semantics.
        # Decline those proposals instead of bypassing the permission check.
        if type(p) is not Reading or not _addressed(turn, p, ""):
            return None
        choice = self.target.classify(turn)
        if choice is None:
            return p if p.act in ("deny", "uncertain") else None
        if type(choice) is not str or choice not in LABELS or choice == "report":
            return None
        if choice == "capacity":
            return p
        if choice in ("deny", "uncertain"):
            return replace(p, act=choice)
        return NoteReading(**dict(vars(p), act=choice))


def register(registry, root, owner):
    for arm in ARMS:
        def create(arm=arm):
            target = Panel(load(root/DIRECTORY.name, arm, seed) for seed in SEEDS)
            return Refine(owner, target)
        registry.register("owners", 1, "target-"+arm, create)
