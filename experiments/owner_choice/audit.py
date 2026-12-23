"""Compare the full typed population with the frozen independent keys."""

from collections import Counter
from copy import deepcopy
import json

from . import oracle
from .episodes import cases
from .records import digest, encode, key, structured


PINS = {
    "pilot": "a3dc94cb2dc7039c9a28e834405114d09fb12bb9786523badf95c2d28eedbc85",
    "fresh": "1b79a7b5e295f43be3edfbb0290fa465d8615f2b0aeaf24a53035b0c4af7b9d0",
}


ADDITIONAL = {
    "household": "e2d9771c6d968e75926a1554317f70929f9f69dac85417c54c9604510a9acbd4",
    "technical": "3246e0b72f6879820c69660c868fb51b5b085ab947bb2400681c3ce1bd08df83",
}


def expected(population):
    rows = oracle.build(population)
    if digest(rows) != (PINS | ADDITIONAL)[population]:
        raise ValueError("Unrecognized independent record set")
    return {key(r): r for r in rows}


def mismatch(actual, trusted):
    """Reject wrong types even where Python equality accepts them."""
    if type(actual) is not dict or actual.keys() != trusted.keys():
        return "schema"
    for stage, fields in (
        ("source", ("format", "manifest_sha256", "query_span")),
        ("branch", ("episode", "revision", "turn", "branch", "parent_turn")),
    ):
        if any(encode(actual[f]) != encode(trusted[f]) for f in fields):
            return stage
    a, b = actual["readings"], trusted["readings"]
    if type(a) is not list or len(a) != len(b):
        return "reading"
    for x, y in zip(a, b):
        if type(x) is not dict or x.keys() != y.keys():
            return "reading"
        for f in ("owner", "item", "container", "capacity", "missing", "source_ids", "spans"):
            if encode(x[f]) != encode(y[f]):
                return "evidence" if f in {"source_ids", "spans"} else "reading"
    for stage, fields in (
        ("partition", ("follow_up", "partition")),
        ("conclusion", ("decision", "refusal_reason", "value", "reply")),
        ("memory", ("history_before", "history_after")),
    ):
        if any(encode(actual[f]) != encode(trusted[f]) for f in fields):
            return stage
    if encode(actual) != encode(trusted):
        return "other"
    return None


def compare(rows, trusted):
    ids = [key(r) for r in rows]
    if len(set(ids)) != len(ids):
        return "duplicate"
    if trusted.keys() - set(ids):
        return "missing"
    if set(ids) - trusted.keys():
        return "unexpected"
    for row in rows:
        error = mismatch(row, trusted[key(row)])
        if error:
            return error
    return None


def corruptions(rows, schedule):
    """Mutations apply to outputs alone, including genuine alternative values."""
    yield "drop", "missing", rows[1:]
    yield "repeat", "duplicate", rows + rows[:1]
    contexts = {(c.episode, c.revision): c for c in schedule}
    reading = next(i for i, r in enumerate(rows) if r["readings"])
    explicit = next(i for i, r in enumerate(rows) if "-explicit" in r["episode"])
    number = next(i for i, r in enumerate(rows) if r["value"] is not None)
    both = next(i for i, r in enumerate(rows) if len(r["readings"]) == 2 and r["value"] is not None)
    ask = next(i for i, r in enumerate(rows) if r["decision"] == "ask")
    left = next(i for i, r in enumerate(rows) if r["branch"] == "0")
    right = left + 1
    if key(rows[right]) != (*key(rows[left])[:-1], "1"):
        raise ValueError("Missing sibling")

    def change(i, path, value):
        copy = rows.copy()
        copy[i] = root = deepcopy(rows[i])
        for part in path[:-1]:
            root = root[part]
        root[path[-1]] = value
        return copy

    def context(i):
        return contexts[key(rows[i])[:2]]

    c = context(explicit)
    alternate = next(o for o in c.owners if o != c.explicit_owner)
    yield "owner", "reading", change(explicit, ("readings", 0, "owner"), alternate)
    c = context(reading)
    item = c.items[1 - c.q]
    yield "item", "reading", change(reading, ("readings", 0, "item"), item)
    r = rows[reading]["readings"][0]
    offset = next(i for i, f in enumerate(c.facts) if f.owner == r["owner"] and f.item == item)
    yield "span", "evidence", change(reading, ("readings", 0, "spans", 0), c.lines[offset])
    changed = next(i for i, r in enumerate(rows) if r["revision"])
    yield "revision", "duplicate", change(changed, ("revision",), 0)
    yield "query", "source", change(0, ("query_span",), rows[0]["query_span"] + " ")
    yield "number", "conclusion", change(number, ("value",), rows[number]["value"] + 1)
    yield "omitted", "reading", change(both, ("readings",), rows[both]["readings"][:1])
    yield "empty", "partition", change(ask, ("partition",), {})
    partition = rows[ask]["partition"]
    a, b = partition
    yield "overlap", "partition", change(ask, ("partition", b), partition[a])
    swap = {a: partition[b], b: partition[a]}
    yield "reversed", "partition", change(ask, ("partition",), swap)
    yield "irrelevant", "partition", change(ask, ("follow_up",), "What time is it?")
    copy = rows.copy()
    for i, j in ((left, right), (right, left)):
        payload = {f: rows[j][f] for f in ("readings", "value", "reply")}
        copy[i] = dict(rows[i], **payload)
    yield "siblings", "reading", copy
    yield "orphan", "branch", change(left, ("parent_turn",), None)
    yield "state", "memory", change(0, ("history_after",), "0"*64)
    yield "boolean", "conclusion", change(number, ("value",), True)


def check(name):
    from . import controls

    schedule = cases(name)
    trusted = expected(name)
    rows = structured(schedule)
    error = compare(rows, trusted)
    if error or digest(rows) != (PINS | ADDITIONAL)[name]:
        raise ValueError(f"{name} failed {error or 'digest'}")
    checks = {}
    for mutation, first, changed in corruptions(rows, schedule):
        checks[mutation] = compare(changed, trusted)
        if checks[mutation] != first:
            raise ValueError(f"{name} missed {mutation}")
    for (episode, rev, turn, branch), row in trusted.items():
        if branch == "invalid":
            regular = episode.removesuffix("-invalid") + "-regular"
            parent = trusted[regular, rev, 1, "-"]
            if parent["decision"] != "ask" or parent["history_after"] != row["history_before"]:
                raise ValueError("Wrong pending snapshot")
        if rev == 1:
            base = trusted[episode, 0, turn, branch]
            for field in ("decision", "value", "readings", "partition", "reply"):
                if row[field] != base[field]:
                    raise ValueError("Unrelated revision changed the target")
    counts = Counter("refusals" if r["decision"] == "refuse" else
                     "changed" if r["revision"] else "original" for r in rows)
    return dict(records=counts, sha256=digest(rows), rejected=checks,
                controls=controls.report(schedule))


if __name__ == "__main__":
    print(json.dumps({name: check(name) for name in PINS}, sort_keys=True, indent=2))
