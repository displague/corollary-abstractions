"""Neural quantity pointers over literal values and session-local identities.

The grammar inputs have no raw magnitudes. Alignment is exact equality,
including for words absent from the vocabulary. No phrase matching here.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path

import torch
from torch import nn

if __package__:
    from .quantity_literals import NUM, SLOTS, WIDTH, Text, parse
else:
    from quantity_literals import NUM, SLOTS, WIDTH, Text, parse

SEEDS = (11, 23, 47)
DIRECTORY = Path(__file__).parent / "results" / "quantity-identity"
KINDS = ("new", "edit", "pass")
PASS = ("pass",)


def _pad(seq, width, blank):
    return list(seq) + [blank] * (width - len(seq))


def _links(source, other):
    """One uniform comparison per possible pointer in either direction."""
    words = set(other.words) - {NUM}
    values = set(other.values)
    rows = []
    for index, pos in enumerate(source.positions):
        overlap = [float(0 <= pos+d < len(source.words) and source.words[pos+d] in words)
                   for d in (-3, -2, -1, 1, 2, 3)]
        rows.append([float(source.values[index] in values), *overlap])
    return _pad(rows, SLOTS, [0.]*7)


def features(text, prior, vocab):
    prior = prior or Text((), ())
    current, previous = set(text.words) - {NUM}, set(prior.words) - {NUM}
    common = len(current & previous)
    matched = len(set(text.values) & set(prior.values))
    summary = [float(bool(prior.values)), common / max(len(current), 1),
               common / max(len(previous), 1), matched / len(text.values),
               matched / max(len(prior.values), 1), len(text.values)/SLOTS,
               len(prior.values)/SLOTS, float(text.words == prior.words)]
    counts = Counter(text.words)
    positions = text.positions
    after = set(text.words[positions[-1]+1:])
    adjacent = Counter(text.words[i+1] for i in positions if i+1 < len(text.words))
    extra = [[float(counts[w] > 1), float(w in previous), float(w in after),
              float(adjacent[w] > 1), float(counts[w] > adjacent[w])]
             for w in text.words]
    return (_pad([vocab.get(w, 1) for w in text.words], WIDTH, 0),
            _pad(extra, WIDTH, [0.]*5), _pad(positions, SLOTS, -1),
            _links(text, prior), _links(prior, text),
            _pad([True]*len(prior.values), SLOTS, False), summary)


def batch(examples, vocab):
    return tuple(torch.tensor(col) for col in zip(*(features(t, p, vocab) for t, p in examples)))


class Reader(nn.Module):
    def __init__(self, vocab, *, identity=True):
        super().__init__()
        self.vocab = vocab
        self.embed = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.encoder = nn.GRU(21 if identity else 19, 24, bidirectional=True, batch_first=True)
        self.action = nn.Sequential(nn.Linear(56, 32), nn.ReLU(), nn.Linear(32, 4))
        self.factor = nn.Linear(48, 1)
        self.denominator = nn.Linear(48, 1)
        self.target = nn.Linear(48, 1)
        self.value = nn.Sequential(nn.Linear(55, 24), nn.ReLU(), nn.Linear(24, 1))
        self.slot = nn.Sequential(nn.Linear(15, 24), nn.ReLU(), nn.Linear(24, 1))

    def forward(self, ids, extra, pos, new, old, prior_mask, summary):
        if self.encoder.input_size == 19:
            extra = extra[:, :, :3]
        h, _ = self.encoder(torch.cat([self.embed(ids), extra], dim=-1))
        pooled = h.masked_fill((ids == 0).unsqueeze(-1), -1e4).amax(1)
        action = self.action(torch.cat([pooled, summary], -1))
        pointers = h.gather(1, pos.clamp(min=0).unsqueeze(-1).expand(-1, -1, h.size(-1)))

        def scores(head, x=pointers, mask=pos >= 0):
            return head(x).squeeze(-1).masked_fill(~mask, -1e4)

        previous = torch.cat([old, summary.unsqueeze(1).expand(-1, SLOTS, -1)], -1)
        divisor = torch.cat([action[:, 3:], scores(self.denominator)], dim=1)
        return (action[:, :3], scores(self.factor), divisor, scores(self.target),
                scores(self.slot, previous, prior_mask), scores(self.value, torch.cat([pointers, new], -1)))

    def save(self, path):
        torch.save({"vocab": self.vocab, "state": self.state_dict()}, path)

    @torch.inference_mode()
    def read(self, text, prior=None):
        action, factor, divisor, unit, slot, value = [x[0] for x in self(*batch([(text, prior)], self.vocab))]
        kind = KINDS[int(action.argmax())]
        if kind == "new" and len(text.values) >= 2:
            pair = sorted(factor.topk(2).indices.tolist())
            d = int(divisor.argmax()) - 1
            if d not in pair and (d == -1 or text.values[d]):
                target = max(pair, key=lambda i: float(unit[i]))
                return ("new", *pair, d), target
        if kind == "edit" and prior:
            if (slot == slot.max()).sum() != 1 or (value == value.max()).sum() != 1:
                return PASS, -1
            return ("edit", int(slot.argmax()), int(value.argmax())), -1
        return PASS, -1

    def predict(self, text, prior=None):
        return self.read(text, prior)[0]

    @torch.inference_mode()
    def expression(self, text, prior=None):
        """Best legal factor set and optional divisor under the existing heads."""
        from itertools import combinations
        if len(text.values) < 2:
            return PASS, -1
        _, factors, divisor, unit, _, _ = [x[0] for x in self(*batch([(text, prior)], self.vocab))]
        candidates = ((float(factors[i] + factors[j] + divisor[d+1]), i, j, d)
                      for i, j in combinations(range(len(text.values)), 2)
                      for d in range(-1, len(text.values))
                      if d not in (i, j) and (d == -1 or text.values[d] != 0))
        _, i, j, d = max(candidates)
        return ("new", i, j, d), i if unit[i] >= unit[j] else j


def load(path):
    saved = torch.load(path, weights_only=True, map_location="cpu")
    model = Reader(saved["vocab"], identity=saved["state"]["encoder.weight_ih_l0"].shape[1] == 21)
    model.load_state_dict(saved["state"])
    return model.eval()


@dataclass(frozen=True)
class Problem:
    text: Text
    program: tuple
    target: int

    @property
    def source(self):
        return next(i for i in self.program[1:3] if i != self.target)

    def compute(self, portion=None):
        _, i, j, d = self.program
        values = self.text.values
        x = values[self.source] if portion is None else portion
        y = values[self.target]
        denominator = values[d] if d != -1 else 1
        return Fraction(x*y, denominator), f"{x} × {y}" + (f" ÷ {denominator}" if d != -1 else "")

    def edited(self, slot, number):
        if self.program[3] == slot and not number:
            raise ValueError("zero divisor")
        return replace(self, text=self.text.update(slot, number))


def consensus(models, text, prior=None):
    decisions = [m.read(text, prior) for m in models]
    if len(set(decisions)) != 1:
        return PASS, -1
    return decisions[0]
