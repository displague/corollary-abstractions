"""Capture a frozen set of competing assignments without reading any keys."""
from hashlib import sha256
import json
from statistics import median
from time import perf_counter

import attachment_evaluation as heads
import native_measurement

HERE = heads.HERE
BINARY = heads.BINARY
digest = heads.digest


def read(lines):
    weights, _ = heads.frozen()
    wire = (weights+"\n"+"\n".join(lines)+"\n").encode("utf8")
    raw, seconds, peak = native_measurement.execute(BINARY, wire, "actions", cwd=HERE.parent)
    replies = list(map(json.loads, raw.splitlines()))
    if not replies or len(replies) != len(lines):
        raise ValueError("lost histories")
    elapsed = [r["ns"] for r in replies]
    return [r["record"] for r in replies], dict(seconds=seconds, peak_bytes=peak,
                                                warm_ns=elapsed, median_ns=median(elapsed))


def capture(histories):
    start = perf_counter()
    import action_evidence as adapter
    heads.verify_archive()
    binary = sha256(BINARY.read_bytes()).hexdigest()
    lines, proposals, inference = adapter.encode(histories)
    rows = proposals["inquiry"].pop("rows")
    records, first = read(lines)
    forward = perf_counter()-start
    backwards, reverse = read(lines[::-1])
    if records != backwards[::-1] or sha256(BINARY.read_bytes()).hexdigest() != binary:
        raise ValueError("order or worker changed")
    result = dict(records=records, inputs=digest(histories), proposals=proposals,
                  weights=heads.MODEL_PIN, wire=digest(lines))
    return dict(evidence=result, semantic_sha256=digest(result), inquiry=rows, raw_sha256=digest(rows),
                costs=dict(inference=inference, forward=first, reverse=reverse,
                           binary_sha256=binary, qualified_forward_seconds=forward))
