"""Scope of a proposed capacity, independent of the object and quantity addresses."""

from pathlib import Path

import torch
from torch import nn

from intro_reader import reader as introductions
from object_reader import SEEDS, encode
from object_roles import Reading, Report, definition

DIRECTORY = Path(__file__).parent / "results" / "limits"
ARMS = ("bag", "ordered")
KINDS = ("capacity", "observed", "report", "hypothetical", "deny")


class Reader(nn.Module):
    def __init__(self, vocab, arm):
        super().__init__()
        self.vocab = vocab
        self.words = nn.Embedding(len(vocab)+3, 24, padding_idx=0)
        self.context = (nn.GRU(24, 32, batch_first=True, bidirectional=True)
                        if arm == "ordered" else None)
        self.head = nn.Linear(128 if self.context else 24, len(KINDS))

    def forward(self, ids):
        x = self.words(ids)
        if self.context is None:
            return self.head(x.sum(1))
        h = self.context(x)[0]
        pad = ids.eq(0).unsqueeze(-1)
        features = torch.cat((h.masked_fill(pad, -1e4).amax(1),
                              h.masked_fill(pad, 0).sum(1) / (~pad).sum(1)), -1)
        return self.head(features)

    @torch.inference_mode()
    def predict(self, turn):
        ids = encode(turn.tokens, self.vocab)[0]
        scores = self(torch.tensor([ids]))
        if not torch.isfinite(scores).all():
            raise ValueError("Non-finite scope scores")
        return KINDS[scores.argmax(1).item()]


def load(directory, arm, seed):
    data = torch.load(directory/f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (data["version"], data["kinds"], data["arm"], data["seed"]) != (1, KINDS, arm, seed):
        raise ValueError("Incompatible scope reader")
    net = Reader(data["vocab"], arm)
    net.load_state_dict(data["state"])
    return net.eval()


class Combine:
    def __init__(self, replay, models):
        self.replay = replay
        self.models = models
        self.requires_approval = bool(models)

    def classify(self, turn):
        if isinstance(turn, Report):
            return self.replay.inventory.classify(turn)
        if self.models:
            yes = sum(m.predict(turn) == "capacity" for m in self.models)
            if 2*yes <= len(self.models):
                # Suppress older definition fallbacks too. Counts and fills stay live.
                return Reading("pass", ())
        first = self.replay.classify(turn)
        if definition(turn, first):
            return first
        other = self.replay.inventory.classify(turn)
        if definition(turn, other):
            return other
        if first.action == "clarify":
            return first
        if other and other.action == "pass":
            return other
        return Reading("fallback", ())


def reader(root, arm):
    replay = introductions(root, "ordered", replay=True, unanimous=False)
    return Combine(replay, [load(root/DIRECTORY.name, arm, seed) for seed in SEEDS])
