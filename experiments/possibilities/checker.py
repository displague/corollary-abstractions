"""Private checker for ADR 0092. Only frozen source masks enter the intersection."""

import json

from .controls import LABELS, ROOT, SOURCE, load


class Rejected(ValueError):
    def __init__(self, stage, detail):
        self.stage = stage
        super().__init__(f"{stage}: {detail}")


def _same(value, expected):
    # Compare against a bounded trusted shape. JSON encoding alone accepts tuples
    # as arrays, while Python equality accepts 1 as True and 0 as False.
    if type(value) is not type(expected):
        return False
    if type(expected) is dict:
        return (all(type(k) is str for k in value) and value.keys() == expected.keys()
                and all(_same(value[k], v) for k, v in expected.items()))
    if type(expected) is list:
        return len(value) == len(expected) and all(map(_same, value, expected))
    return value == expected


def verify_readings(readings):
    """Bind speakers and acts before attempting any formula evaluation."""
    try:
        roster = load(ROOT / "sources.json", SOURCE)
    except (ValueError, OSError) as error:
        raise Rejected("freeze", str(error)) from error
    lines = readings.get("sources") if type(readings) is dict else None
    sources = roster["sources"]
    if type(lines) is not list or len(lines) != len(sources) or any(
            type(s) is not dict for s in lines):
        raise Rejected("roster", "source list")
    for field in ("id", "speaker", "force", "polarity", "formula", "text"):
        for line, trusted in zip(lines, sources):
            if not _same(line.get(field), trusted[field]):
                raise Rejected(field, trusted["id"])
    if not _same(readings, roster):
        raise Rejected("roster", "manifest mismatch")
    return roster


def _checked_inputs(readings, masks):
    roster = verify_readings(readings)
    try:
        labels = load(ROOT / "labels.json", LABELS)
    except (ValueError, OSError) as error:
        raise Rejected("freeze", str(error)) from error
    if not _same(masks, labels["masks"]):
        raise Rejected("mask", "source mask mismatch")
    return roster, labels


def verify_sources(readings, masks):
    """Check the entire roster and every signed mask before combining claims."""
    _checked_inputs(readings, masks)


def _result(rows, column):
    if not rows:
        return ["inconsistent", None, []]
    false = next((row for row in rows if row[column] == "0"), None)
    true = next((row for row in rows if row[column] == "1"), None)
    if false and true:
        return ["open", None, [false, true]]
    return ["forced", true is not None, rows]


def _expected(roster, labels):
    sources = {s["id"]: s for s in roster["sources"]}
    cases = {c["id"]: c["sources"] for c in roster["cases"]}
    pairs = [(case, view) for case in cases for view in roster["views"]]
    if (labels["manifest_sha256"] != SOURCE or labels["masks"].keys() != sources.keys()
            or [(c, v) for c, v, *_ in labels["views"]] != pairs):
        raise Rejected("freeze", "label coverage")
    expected = {}
    for case, view, accepted, deferred, bits, red, blue in labels["views"]:
        ids = cases[case]
        active, held = [], []
        for name in ids:
            force = sources[name]["force"]
            if force == "assert" or (force == "report" and view == "assumed"):
                active.append(name)
            else:
                held.append([name, force])
        allowed = 0b1111
        for name in active:
            allowed &= int(labels["masks"][name], 2)
        if (active, held, f"{allowed:04b}") != (accepted, deferred, bits):
            raise Rejected("freeze", f"{case} {view} partition or intersection")
        rows = [row for row, bit in zip(roster["assignments"], bits, strict=True) if bit == "1"]
        for col, query in enumerate(roster["objects"]):
            result = (red, blue)[col]
            if not _same(result, _result(rows, col)):
                raise Rejected("freeze", f"{case} {view} {query} result")
            expected[case, view, query] = {
                "format": "possibility_record/1", "manifest_sha256": SOURCE,
                "case": case, "view": view, "query": query,
                "sources": ids, "spans": [sources[s]["text"] for s in ids],
                "accepted": accepted, "deferred": deferred, "bits": bits,
                "status": result[0], "answer": result[1], "witnesses": result[2],
            }
    return expected


def _canonical(records):
    return json.dumps(records, sort_keys=True, separators=(",", ":")).encode("utf-8")


def verify(readings, masks, records):
    """Reject the first failed stage. No submitted record can supply a trusted value."""
    roster, labels = _checked_inputs(readings, masks)
    expected = _expected(roster, labels)
    if type(records) is not list:
        raise Rejected("schema", "record list")
    indexed = {}
    for row in records:
        if type(row) is not dict or any(type(k) is not str for k in row):
            raise Rejected("schema", "record object")
        key = tuple(row.get(k) for k in ("case", "view", "query"))
        if any(type(k) is not str for k in key):
            raise Rejected("schema", "record key")
        if key in indexed:
            raise Rejected("duplicate", key)
        if key not in expected:
            raise Rejected("extra", key)
        indexed[key] = row
    for key, gold in expected.items():
        if key not in indexed:
            raise Rejected("missing", key)
        if indexed[key].keys() != gold.keys():
            raise Rejected("schema", key)
    for stage, fields in (
        ("provenance", ("format", "manifest_sha256", "sources", "spans")),
        ("partition", ("accepted", "deferred")),
        ("bits", ("bits",)),
        ("conclusion", ("status", "answer")),
        ("witness", ("witnesses",)),
    ):
        for key, gold in expected.items():
            if any(not _same(indexed[key][f], gold[f]) for f in fields):
                raise Rejected(stage, key)
    # A view swap must fail the relevant semantic check before replay order.
    if _canonical(records) != _canonical(list(expected.values())):
        raise Rejected("order", "noncanonical replay")
