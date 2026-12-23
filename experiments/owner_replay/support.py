"""Combine a frozen property classifier with a symbolic source intersection.

Keep unsupported digit-bearing statements visible. This is an offline
experiment, with no writes to the user's approved facts.
"""
from dataclasses import dataclass
import re

import torch

from experiments.owner_choice import learn
from . import inventory
from .scope_fit import LABELS


@dataclass(frozen=True)
class Statement:
    text: str
    terms: frozenset[str]
    kind: str | None
    count: int | None


def discriminators(rows, query):
    """Ignore terms absent everywhere, or present in every numeric statement."""
    if len(rows) < 2:
        return frozenset()
    common = rows[0].terms.intersection(*(row.terms for row in rows[1:]))
    mentioned = frozenset().union(*(row.terms for row in rows))
    return (mentioned - common) & query.terms


@dataclass(frozen=True)
class Verdict:
    kind: str
    rows: tuple[Statement, ...]


def decide(rows, query, identify=discriminators, *, endorsed=None):
    """Every mentioned discriminator must appear on the same supporting line."""
    terms = identify(rows, query)
    if len(terms) < 2:
        return None
    matching = tuple(r for r in rows if terms <= r.terms)
    if not matching:
        return Verdict("missing", ())
    if endorsed is not None:
        # Retain every identifier, even when its value is disavowed. Unknown
        # support cannot establish either absence or an undisputed value.
        batch = getattr(endorsed, "batch", None)
        flags = (tuple(batch([r.text for r in matching])) if batch is not None
                 else tuple(endorsed(r.text) for r in matching))
        if len(flags) != len(matching):
            raise ValueError("Incomplete endorsement predictions")
        if any(type(flag) is not bool for flag in flags):
            return None
        accepted = tuple(r for r, flag in zip(matching, flags, strict=True) if flag)
        if not accepted:
            return Verdict("unconfirmed", matching)
        matching = accepted
    if any(r.kind is None or r.count is None for r in matching):
        return None
    asked = tuple(r for r in matching if r.kind == query.kind)
    if not asked:
        return Verdict("missing", matching)
    if len({r.count for r in asked}) > 1:
        return Verdict("conflict", asked)
    return Verdict("number", asked[:1])


def render(query, verdict):
    label = "limit" if query.kind == "limit" else "current count"
    sources = tuple(row.text for row in verdict.rows)
    if verdict.kind == "number":
        action = verdict.rows[0].count
        text = f"The {label} is {action}."
        reason = "I used the matching observation."
    elif verdict.kind == "conflict":
        action = "conflict"
        text = f"I have conflicting values for the {label}. Which one should I use?"
        reason = "These observations disagree."
    elif verdict.kind == "unconfirmed":
        action = "missing"
        text = f"I don't have a confirmed {label} for that combination."
        reason = "I found a mention but couldn't treat it as a direct observation."
    else:
        action = "missing"
        text = f"I don't have a {label} for that combination."
        reason = ("The matching observation is about another quantity." if sources
                  else "I couldn't match all the references to one statement.")
    evidence = " ".join(f"“{s}”" for s in sources)
    return inventory.Proposal(action, query.kind, text, f"{reason} {evidence}".strip(), sources)


class Reader:
    """Shared lexical statistics, different predictions of the requested property."""
    def __init__(self, sparse, model=None):
        self.sparse, self.model = sparse, model

    @torch.inference_mode()
    def classify(self, text, tokens):
        if not 0 < len(tokens) < learn.WIDTH:
            return None
        if self.model is None:
            return self.sparse.classify(text)
        inputs = learn.encode(tokens, self.model.vocab, self.model.arm)
        scores, _ = self.model(*(torch.tensor([v]) for v in inputs))
        if not scores.isfinite().all():
            return None
        return LABELS[scores[0].argmax().item()]

    def read(self, text):
        tokens = learn.tokenize(text)
        terms = frozenset(t.casefold() for t in tokens if t.isalpha() and
                          self.sparse.freq.get(t.casefold(), 0) <= 1)
        digits = [t for t in tokens if t.isdecimal()]
        label = self.classify(text, tokens)
        if not digits:
            if label in ("ask_now", "ask_limit"):
                return Statement(text, terms, label[4:], None), True
            return None, False
        if (len(digits) != 1 or len(digits[0]) > 12 or re.search(r"[-−+]\s*\d", text)
                or label not in ("limit", "now")):
            return Statement(text, terms, None, None), False
        return Statement(text, terms, label, int(digits[0])), False


class Candidate:
    render = staticmethod(render)

    def __init__(self, reader, *, hide_request=False, identify=discriminators, endorsed=None):
        self.reader = reader
        self.hide_request = hide_request
        self.identify = identify
        self.endorsed = endorsed
        self.reset()

    def reset(self):
        self.lines = ()
        self.last = self.pending = None

    def reply(self, text):
        self.last = None
        row, ask = self.reader.read(text)
        if ask:
            rows = tuple(r for r in self.lines if r is not None)
            if self.hide_request:
                # Only use request detection. Never give the control its terms or property.
                prior = rows[-1] if rows else None
                if prior is None or prior.kind is None:
                    return None
                row = Statement("", prior.terms, prior.kind, None)
            verdict = decide(rows, row, self.identify, endorsed=self.endorsed)
            if verdict:
                self.last = self.render(row, verdict)
                return self.last.text, self.last.basis
        self.lines = (*self.lines, row)[-7:]
        return self.observed(row)

    def observed(self, row):
        """An experimental subclass may respond to a forwarded observation."""
        return None
