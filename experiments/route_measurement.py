"""Compare three readings on identical pre-action neural proposals before scoring."""
from hashlib import sha256
import json
from statistics import median
from time import perf_counter

import action_measurement as worker
import native_measurement

digest = worker.digest
HERE = worker.HERE
MODES = ("actions", "routes", "request")


def run(lines, mode):
    if mode == "actions":
        return worker.read(lines)
    weights, _ = worker.heads.frozen()
    wire = (weights+"\n"+"\n".join(lines)+"\n").encode("utf8")
    raw, seconds, peak = native_measurement.execute(worker.BINARY, wire, mode, cwd=HERE.parent)
    replies = list(map(json.loads, raw.splitlines()))
    if not replies or len(replies) != len(lines):
        raise ValueError("lost comparison row")
    elapsed = [r["ns"] for r in replies]
    return [r["record"] for r in replies], dict(seconds=seconds, peak_bytes=peak,
                                                warm_ns=elapsed, median_ns=median(elapsed))


def compare(lines):
    records, clocks = {}, {}
    for mode in MODES:
        forward, first = run(lines, mode)
        backward, repeat = run(lines[::-1], mode)
        if forward != backward[::-1]:
            raise ValueError("order changed route choice")
        records[mode] = forward
        clocks[mode] = dict(forward=first, reverse=repeat)
    for frozen, direct, reconsidered in zip(*records.values(), strict=True):
        for row in (direct, reconsidered):
            if row["pool"] != frozen["pool"]:
                raise ValueError("different source evidence")
        if direct["routes"]["paths"] != reconsidered["routes"]["paths"]:
            raise ValueError("changed path set")
        if reconsidered["routes"]["review"] is None and direct != reconsidered:
            raise ValueError("revision without request")
    return records, clocks


def capture(histories):
    start = perf_counter()
    import action_evidence as adapter
    worker.heads.verify_archive()
    binary = sha256(worker.BINARY.read_bytes()).hexdigest()
    lines, proposals, inference = adapter.encode(histories)
    rows = proposals["inquiry"].pop("rows")
    ready = perf_counter()
    records, clocks = compare(lines)
    if sha256(worker.BINARY.read_bytes()).hexdigest() != binary:
        raise ValueError("changed worker")
    result = dict(records=records, inputs=digest(histories), proposals=proposals,
                  weights=worker.heads.MODEL_PIN, wire=digest(lines))
    return dict(evidence=result, semantic_sha256=digest(result), inquiry=rows, raw_sha256=digest(rows),
                costs=dict(inference=inference, modes=clocks, binary_sha256=binary,
                           adapter_seconds=ready-start, all_seconds=perf_counter()-start))
