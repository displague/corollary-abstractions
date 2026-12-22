"""Select the words about a quantity, retaining source addresses in the full turn."""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import torch
from torch import nn

from limit_reader import KINDS, SEEDS, encode, reader as gates
from object_roles import Reading, Report, definition
from relation_types import Utterance

DIRECTORY = Path(__file__).parent/"results"/"focus"
PASS = Reading("pass", ())


@dataclass(frozen=True)
class Focus:
    kind: str | None
    start: int
    stop: int


class Reader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.words = nn.Embedding(len(vocab)+3, 32, padding_idx=0)
        self.context = nn.GRU(32, 48, batch_first=True, bidirectional=True)
        self.boundary = nn.Linear(96, 2)
        self.intent = nn.Sequential(nn.Linear(192, 48), nn.Tanh(), nn.Linear(48, len(KINDS)))

    def forward(self, ids):
        h = self.context(self.words(ids))[0]
        pad = ids.eq(0).unsqueeze(-1)
        links = self.boundary(h).masked_fill(pad, -1e4)
        quantity = ids.eq(2).unsqueeze(-1)
        local = (h*quantity).sum(1) / quantity.sum(1).clamp_min(1)
        return self.intent(torch.cat((local, h.masked_fill(pad, -1e4).amax(1)), -1)), links

    @torch.inference_mode()
    def predict(self, turn):
        ids = encode(turn.tokens, self.vocab)[0]
        logits, links = self(torch.tensor([ids]))
        if not torch.isfinite(logits).all() or not torch.isfinite(links).all():
            raise ValueError("Non-finite focus output")
        start, end = links[0].argmax(0).tolist()
        return Focus(KINDS[logits[0].argmax().item()], start, end+1)


def load(directory, seed):
    data = torch.load(directory/f"focus-{seed}.pt", weights_only=True, map_location="cpu")
    if (data["version"], data["seed"], data["kinds"]) != (1, seed, KINDS):
        raise ValueError("Unexpected focus checkpoint")
    net = Reader(data["vocab"])
    net.load_state_dict(data["state"])
    return net.eval()


def majority(items):
    item, n = Counter(items).most_common(1)[0]
    return item if 2*n > len(items) else None


def locate(turn, models):
    votes = [m.predict(turn) for m in models]
    kind = majority([v.kind for v in votes])
    span = majority([(v.start, v.stop) for v in votes])
    if span is None or not covers(turn, *span):
        span = 0, len(turn.tokens)
    return Focus(kind, *span)


def covers(turn, start, stop):
    return (type(start) is int and type(stop) is int and 0 <= start < stop <= len(turn.tokens)
            and all(start <= i < stop for i, _ in turn.quantities))


def selected(turn, start, stop):
    if not covers(turn, start, stop):
        raise ValueError("Invalid quantity span")
    return Utterance(turn.tokens[start:stop], tuple((i-start, n) for i, n in turn.quantities))


def project(turn, downstream, start, stop):
    if not covers(turn, start, stop):
        return PASS
    if (start, stop) == (0, len(turn.tokens)):
        return downstream.classify(turn)
    part = selected(turn, start, stop)
    reading = downstream.classify(part)
    if definition(part, reading):
        tags = ("none",)*start + reading.roles + ("none",)*(len(turn.tokens)-stop)
        proposal = Reading("define", tags)
        if definition(turn, proposal):
            return proposal
    # Never let approval of one fragment authorize a different full-turn proposal.
    if getattr(reading, "action", None) == "clarify":
        return reading
    return PASS


class Focused:
    requires_approval = True

    def __init__(self, downstream, models, *, check=True, crop=True):
        self.downstream = downstream
        self.models = models
        self.check = check
        self.crop = crop

    def classify(self, turn):
        if isinstance(turn, Report):
            return self.downstream.classify(turn)
        focus = locate(turn, self.models)
        if self.check and focus.kind != "capacity":
            return PASS
        if not self.crop:
            return self.downstream.classify(turn)
        return project(turn, self.downstream, focus.start, focus.stop)


def reader(root):
    return Focused(gates(root, "ordered"), [load(root/DIRECTORY.name, s) for s in SEEDS])
