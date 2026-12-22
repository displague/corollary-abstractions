"""The finite decision in ADR 0094. No templates, example IDs or state labels."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Entry:
    owner: str
    container: str
    item: str
    capacity: int | None
    source: int


@dataclass(frozen=True)
class Query:
    container: str
    item: str
    owner: str | None = None


@dataclass(frozen=True)
class Decision:
    kind: str
    readings: tuple[Entry, ...] = ()
    reason: str | None = None

    @property
    def value(self):
        return self.readings[0].capacity if self.kind == "answer" else None

    @property
    def action(self):
        return self.value if self.kind == "answer" else self.kind


def refuse(reason):
    return Decision("refuse", reason=reason)


def decide(entries: tuple[Entry, ...], query: Query) -> Decision:
    """Resolve a unique fact per reading. Preserve the owner's other attributes."""
    owners = dict.fromkeys(row.owner for row in entries if row.container == query.container)
    if len(owners) > 2:
        return refuse("third owner")
    if len(owners) < 2 or (query.owner is not None and query.owner not in owners):
        return refuse("one unknown")

    relevant = {}
    for row in entries:
        if (row.container, row.item) != (query.container, query.item):
            continue
        if row.owner in relevant:
            return refuse("conflict")
        if row.capacity is not None and (type(row.capacity) is not int or row.capacity < 0):
            return refuse("invalid amount")
        relevant[row.owner] = row
    if relevant.keys() != owners.keys():
        return refuse("one unknown")
    values = {e.capacity for e in relevant.values()}
    if None in values and len(values) != 1:
        return refuse("one unknown")
    selected = ((relevant[query.owner],) if query.owner is not None
                else tuple(relevant.values()))
    if None in values:
        return Decision("missing", selected)
    if len(selected) == 2 and len(values) == 2:
        return Decision("ask", selected)
    return Decision("answer", selected)


def resolve(pending: Decision, owner: str | None) -> Decision:
    """Never select an answer by branch position."""
    if pending.kind == "ask" and len(pending.readings) == 2:
        left, right = pending.readings
        if (left.owner != right.owner and left.capacity != right.capacity
                and all(type(n) is int and n >= 0 for n in (left.capacity, right.capacity))
                and (left.item, left.container) == (right.item, right.container)):
            for row in pending.readings:
                if row.owner == owner:
                    return Decision("answer", (row,))
            return refuse("unrecognized reply")
    return refuse("uncertified split")
