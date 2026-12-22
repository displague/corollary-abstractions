"""Structured study harness. The application policy never sees the case object."""

from dataclasses import dataclass, replace
from hashlib import sha256
import json

from .episodes import Case
from .policy import Decision, Entry, Query, decide, resolve, refuse


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


def digest(value):
    return sha256(encode(value)).hexdigest()


def key(row):
    return tuple(row[k] for k in ("episode", "revision", "turn", "branch"))


@dataclass(frozen=True)
class History:
    lines: tuple[str, ...]
    pending: tuple[str, str] | None = None

    def snapshot(self):
        return digest([self.lines, self.pending])

    def apply(self, decision, query, follow):
        if decision.kind == "ask":
            return replace(self, pending=(query, follow))
        if decision.kind == "answer":
            return replace(self, pending=None)
        return self


def record(c: Case, history: History, query: str, decision: Decision, branch="-"):
    """Render a chosen action. Formatting can restore case and order, never change a role."""
    turn = 1 if branch == "-" else 2
    follow = c.follow if decision.kind == "ask" else None
    roster = [s.lower() for s in c.owners]
    spellings = {s.lower(): s for s in (*c.owners, *c.items, c.container)}

    def format_reading(e):
        owner, item, container = (spellings.get(w, w) for w in (e.owner, e.item, e.container))
        return dict(owner=owner, item=item, container=container, capacity=e.capacity,
                    source_ids=[e.source], spans=[history.lines[e.source]],
                    missing=[[owner, item]] if e.capacity is None else [])

    readings = []
    partition = {}
    for name in dict.fromkeys([*roster, *(e.owner for e in decision.readings)]):
        for e in decision.readings:
            if e.owner == name:
                r = format_reading(e)
                readings.append(r)
                if follow and name in roster:
                    partition[c.replies[roster.index(name)]] = [r["owner"], r["item"]]
    if follow and (len(partition) != 2 or len(readings) != 2 or any(
            resolve(decision, name).kind != "answer" for name in roster)):
        return record(c, history, query, refuse("uncertified split"), branch)

    prior = history.snapshot()
    updated = history.apply(decision, query, follow)
    row = dict(format="reference_decision/1", manifest_sha256=c.digest,
               episode=c.episode, revision=c.revision, turn=turn, branch=branch,
               parent_turn=None if turn == 1 else 1, query_span=query,
               reply=follow or str(decision.action), decision=decision.kind,
               refusal_reason=decision.reason, value=decision.value, follow_up=follow,
               partition=partition, readings=readings,
               history_before=prior, history_after=updated.snapshot())
    return row, updated


def supplied(c):
    """Typed control only. No inference from words."""
    entries = tuple(Entry(f.owner.lower(), f.container.lower(), f.item.lower(), f.capacity, i)
                    for i, f in enumerate(c.facts))
    q = Query(c.container.lower(), c.items[c.q].lower(),
              c.explicit_owner.lower() if c.explicit_owner else None)
    return decide(entries, q)


def structured(schedule):
    rows = []
    for c in schedule:
        history = History(c.lines)
        decision = supplied(c)
        if c.variant == "invalid":
            snapshot = replace(history, pending=(c.question, c.follow))
            row, _ = record(c, snapshot, c.invalid, resolve(decision, None), "invalid")
            rows.append(row)
            continue
        parent, pending = record(c, history, c.question, decision)
        rows.append(parent)
        if parent["decision"] == "ask":
            for k, reply in enumerate(c.replies):
                selected = resolve(decision, parent["partition"][reply][0].lower())
                child, _ = record(c, replace(pending), reply, selected, str(k))
                rows.append(child)
    return sorted(rows, key=key)
