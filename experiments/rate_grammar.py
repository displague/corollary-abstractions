"""Tiny word taggers for changes to an existing rate example.

Only one-word tokenization and literal values are external. The recurrent
model learns what to apply and where. See docs/DESIGN-rate-grammar.md.
"""

from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import re

import torch
from torch import nn


SEEDS = (11, 23, 47)
LABELS = ("ignore", "rate", "span", "off", "undo")
LIMIT = 48
DIRECTORY = Path(__file__).parent / "results" / "rate-grammar"
VALUES = {
    "factor": {"half": "1/2", "twice": "2", "thrice": "3", "quarter": "1/4"},
    "verb": {"halve": "1/2", "double": "2", "triple": "3", "quadruple": "4"},
    "past": {"halved": "1/2", "doubled": "2", "tripled": "3", "quadrupled": "4"},
    "gerund": {"halving": "1/2", "doubling": "2", "tripling": "3", "quadrupling": "4"},
    "ordinal": {word: str(i) for i, word in enumerate(
        "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split(), 1)},
    "count": {word: str(i) for i, word in enumerate(
        "one two three four five six seven eight nine ten eleven twelve".split(), 1)},
}
VALUES["ordinal"]["other"] = "2"
LEXICON = {word: (f"<{kind}>", value)
           for kind, group in VALUES.items() for word, value in group.items()}


def literals(text):
    """Return (lexical token, external magnitude) without reading a neighbor."""
    words = re.findall(r"\d+(?:st|nd|rd|th)?|[a-z]+(?:'[a-z]+)?|[^\s]",
                       text.casefold().replace("’", "'"))
    for word in words:
        if word in LEXICON:
            yield LEXICON[word]
        elif match := re.fullmatch(r"([1-9]\d{0,5})(st|nd|rd|th)?", word):
            yield ("<ordinal>" if match[2] else "<count>"), match[1]
        else:
            yield word, None


def decode(tokens, labels):
    """Only type constraints. No fallback attachment or grammar repair."""
    result = []
    assigned = set()
    for (word, value), label in zip(tokens, labels, strict=True):
        role = LABELS[label]
        if role == "ignore":
            continue
        if role in assigned:
            return []
        if role == "undo":
            if assigned or value is not None:
                return []
            value = "1"
        elif role == "off":
            if word not in {"<ordinal>", "<count>"}:
                return []
        elif word not in {"<factor>", "<verb>", "<past>", "<gerund>"}:
            return []
        result.append([role, value])
        assigned.add(role)
    return result


class Tagger(nn.Module):
    """One tag per word. The control has no position or recurrence."""

    def __init__(self, vocabulary, architecture):
        super().__init__()
        self.vocabulary = vocabulary
        self.architecture = architecture
        self.embed = nn.Embedding(len(vocabulary), 20, padding_idx=0)
        if architecture == "gru":
            self.encoder = nn.GRU(20, 28, batch_first=True, bidirectional=True)
            self.head = nn.Linear(56, len(LABELS))
        elif architecture == "bag":
            self.encoder = nn.Sequential(nn.Linear(40, 96), nn.ReLU(), nn.Linear(96, 48), nn.ReLU())
            self.head = nn.Linear(48, len(LABELS))
        else:
            raise ValueError(architecture)

    def forward(self, x):
        e = self.embed(x)
        if self.architecture == "gru":
            h, _ = self.encoder(e)
        else:
            pooled = e.sum(1, keepdim=True) / (x != 0).sum(1).clamp(min=1)[:, None, None]
            h = self.encoder(torch.cat((e, pooled.expand_as(e)), -1))
        return self.head(h)

    def indices(self, words):
        return [self.vocabulary.get(word, 1) for word in words] + [0] * (LIMIT - len(words))

    @torch.inference_mode()
    def read(self, text):
        tokens = tuple(literals(text))
        if not 1 <= len(tokens) <= LIMIT:
            return []
        x = torch.tensor([self.indices([word for word, _ in tokens])])
        labels = self(x)[0, :len(tokens)].argmax(-1).tolist()
        return decode(tokens, labels)

    def save(self, path):
        torch.save({"architecture": self.architecture, "vocabulary": self.vocabulary,
                    "state": self.state_dict()}, path)


def load(path):
    bundle = torch.load(path, weights_only=True, map_location="cpu")
    model = Tagger(bundle["vocabulary"], bundle["architecture"])
    model.load_state_dict(bundle["state"])
    return model.eval()


def apply(program, history):
    """Preview only. Reuse exact schedule semantics on the caller's snapshots."""
    from dataclasses import replace

    if not program or not history:
        return None
    current = history[-1]
    for role, literal in program:
        if role == "undo":
            if len(history) < 2:
                return None
            current = history[-2]
        elif role == "off":
            current = replace(current, rest_every=int(literal), rest_start_day=0)
        elif role in {"rate", "span"}:
            field = getattr(current, role)
            field = replace(field, value=field.value * Fraction(literal))
            current = replace(current, **{role: field})
        else:
            raise ValueError(role)
    try:
        current.amount()
    except ValueError:
        return None
    return current
