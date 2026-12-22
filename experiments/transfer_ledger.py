"""Session-local experimental transfer proposals. No learned arithmetic or text routing."""
from dataclasses import dataclass

from quantity_literals import parse
from transfer_roles import tokens, _validate, NONE


@dataclass(frozen=True)
class Event:
    giver: str
    recipient: str
    amount: int
    unit: str
    evidence: str
    addresses: tuple


@dataclass(frozen=True)
class Result:
    status: str
    value: int | None = None
    evidence: tuple = ()


class Ledger:
    def __init__(self):
        self.events = []
        self.unresolved = False

    def reset(self):
        self.events.clear()
        self.unresolved = False

    def apply(self, raw, proposal):
        """One external identity table, with no knowledge of question pairs."""
        if len(raw) > 600 or not raw.isascii():
            self.unresolved = True
            return Result("unsupported")
        words = tokens(raw)
        keys = tuple(x.lower() for x in words)
        people = {name for e in self.events for name in (e.giver, e.recipient)}
        try:
            _validate(words, proposal)
        except (TypeError, ValueError):
            proposal = NONE
        kind, giver, recipient, amount, unit, target = proposal
        numeric = any(w.isdigit() for w in words)
        if kind == 1:
            text = parse(raw)
            a, b, item = keys[giver], keys[recipient], keys[unit]
            if (not text or len(text.values) != 1 or len(words[amount]) > 8 or
                    len({a, b, item}) != 3 or int(words[amount]) != text.values[0]):
                self.unresolved = True
                return Result("invalid")
            event = Event(a, b, text.values[0], item, raw, tuple(proposal))
            self.events.append(event)
            return Result("proposed", evidence=(event,))
        if kind == 2 and not numeric:
            person = keys[target]
            related = tuple(e for e in self.events if person in (e.giver, e.recipient))
            if self.unresolved or len({e.unit for e in related}) != 1:
                return Result("unresolved")
            delta = sum(e.amount if e.recipient == person else -e.amount for e in related)
            return Result("answered", delta, related)
        if numeric or people.intersection(keys):
            self.unresolved = True
            return Result("unresolved")
        return Result("unrelated")


def consensus(proposals):
    first, *rest = proposals
    return first if all(v == first for v in rest) else NONE
