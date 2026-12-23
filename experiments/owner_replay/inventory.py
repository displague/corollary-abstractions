"""A bounded, offline inventory reader at Chat's existing candidate interface.

The learned component proposes property and role positions. Spelling, lookup,
conflict checks, source identity and numeric literal copying remain exact.
"""
from dataclasses import dataclass
import re

import torch

from experiments.owner_choice import learn
from .scope_fit import LABELS


@dataclass(frozen=True)
class Reading:
    line: str
    attribute: str
    person: str | None
    item: str | None
    place: str | None
    amount: int | None


@dataclass(frozen=True)
class Proposal:
    action: int | str
    attribute: str
    text: str
    basis: str
    sources: tuple[str, ...]


@torch.inference_mode()
def interpret(text, model, sparse):
    """Return a proposed frame for one statement or inquiry, or decline."""
    tokens = learn.tokenize(text)
    if not 0 < len(tokens) < learn.WIDTH:
        return None
    numbers = [i+1 for i, t in enumerate(tokens) if t.isdecimal()]
    if len(numbers) > 1 or re.search(r"[-−+]\s*\d", text):
        return None
    if numbers and len(tokens[numbers[0]-1]) > 12:
        return None
    who = what = where = None
    if model is not None:
        inputs = learn.encode(tokens, model.vocab, model.arm)
        scores, roles = model(*(torch.tensor([v]) for v in inputs))
        if not (scores.isfinite().all() and roles.isfinite().all()):
            return None
        label = LABELS[scores[0].argmax().item()]
        person, place, item, amount = roles[0].argmax(0).tolist()
        if (not person or not item or person == item or amount != next(iter(numbers), 0)
                or place in (person, item, amount) and place != 0):
            return None
        who, what = tokens[person-1].casefold(), tokens[item-1].casefold()
        where = tokens[place-1].casefold() if place else None
        if not (who.isalpha() and what.isalpha() and who != what):
            return None
    if sparse is not None:
        label = sparse.classify(text)
    if label == "other" or label.startswith("ask_") == bool(numbers):
        return None
    return Reading(text, label.removeprefix("ask_"), who, what, where,
                   int(tokens[numbers[0]-1]) if numbers else None)


def answer(frames, question, selector=None):
    """Distinguish a known quantity of another kind from a lack of evidence."""
    candidates = {True: [], False: []}
    for frame in frames:
        if frame is None or frame.amount is None:
            continue
        if selector is None and (frame.person, frame.item) != (question.person, question.item):
            continue
        candidates[frame.attribute == question.attribute].append(frame)
    chosen = None
    for requested in (True, False):
        options = candidates[requested]
        if not options:
            continue
        if selector is not None:
            index = selector.select([f.line for f in options], question.line)
            if index is None:
                continue
            chosen = options[index]
        elif len(options) == 1:
            chosen = options[0]
        else:
            # Repeated or conflicting evidence requires a richer state model.
            return None
        break
    if chosen is None:
        return None
    label = "limit" if question.attribute == "limit" else "current count"
    if chosen.attribute == question.attribute:
        act = chosen.amount
        response = f"The {label} is {act}."
        basis = f"I used this statement about the {label}."
    else:
        act = "missing"
        response = f"I don't know the {label}."
        basis = "The quantity I found answers a different question."
    return Proposal(act, question.attribute, response, f"{basis} “{chosen.line}”", (chosen.line,))


class Candidate:
    """Hold a bounded set of unverified inputs in this chat only."""
    def __init__(self, model=None, sparse=None):
        if model is None and sparse is None:
            raise ValueError("Select a reader")
        self.model, self.sparse = model, sparse
        self.reset()

    def reset(self):
        self.lines = ()
        self.pending = self.last = None

    def reply(self, text):
        self.last = None
        reading = interpret(text, self.model, self.sparse)
        if reading is not None and reading.amount is None:
            self.last = answer(self.lines, reading, self.sparse if self.model is None else None)
        if self.last is None:
            self.lines = (*self.lines, reading)[-7:]
            return None
        return self.last.text, self.last.basis
