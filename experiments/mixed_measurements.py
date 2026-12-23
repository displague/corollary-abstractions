"""Capture Rust split-quantity decisions before any keys are read."""
from collections import Counter
from hashlib import sha256
import json
import os
from statistics import median

import role_suggestions as roles
import native_measurement

HERE = roles.original.HERE
digest = roles.digest
BINARY = HERE/"rust_executor/target/release"/("lesson_reasoning.exe" if os.name == "nt" else "lesson_reasoning")
ARMS = ("order", "zero", "review", "direct", "tie")


def read(lines):
    wire = ("\n".join(lines)+"\n").encode("utf8")
    raw, seconds, peak = native_measurement.execute(BINARY, wire, "mixed", cwd=HERE.parent)
    records = [json.loads(line) for line in raw.splitlines()]
    if len(records) != len(lines):
        raise ValueError("dropped history")
    elapsed = [r.pop("ns") for r in records]
    clocks = [arm.pop("ns") for r in records for arm in (r["original"], r["tie"]) if arm and "ns" in arm]
    return records, dict(seconds=seconds, peak_bytes=peak, warm_ns=elapsed,
                         comparison_ns=clocks, median_ns=median(elapsed))


def capture(histories):
    lines, proposals, inference = roles.encode(histories)
    records, first = read(lines)
    backwards, reverse = read(lines[::-1])
    if records != backwards[::-1]:
        raise ValueError("order changed readings")
    result = dict(records=records, inputs=digest(histories), proposals=proposals,
                  wire=digest(lines))
    return dict(evidence=result, semantic_sha256=digest(result),
                costs=dict(inference=inference, forward=first, reverse=reverse,
                           binary_sha256=sha256(BINARY.read_bytes()).hexdigest()))
