"""Capture unit expressions in both orders with no reference answers."""
from hashlib import sha256
import json
from statistics import median
from time import perf_counter

import native_measurement
import route_measurement as previous

worker = previous.worker
HERE = previous.HERE
digest = previous.digest
PIN = "916acf2f03c60c2a0a286785da311046567511b8f260b717e93f7183cdd98562"


def frozen():
    line, = (HERE/"unit_edge_weights.txt").read_bytes().splitlines()
    if sha256(line).hexdigest() != PIN:
        raise ValueError("edge weights changed")
    return line.decode("ascii")


def run(lines, mode="expressions"):
    wire = "\n".join((worker.heads.frozen()[0], frozen(), *lines, "")).encode()
    raw, seconds, peak = native_measurement.execute(worker.BINARY, wire, mode, cwd=HERE.parent)
    rows = list(map(json.loads, raw.splitlines()))
    if not rows or len(rows) != len(lines):
        raise ValueError("missing expression proposals")
    ns = [row["ns"] for row in rows]
    return [row["record"] for row in rows], dict(seconds=seconds, peak_bytes=peak,
                                                 warm_ns=ns, median_ns=median(ns))


def compare(lines, expected):
    forward, first = run(lines)
    reverse, repeat = run(lines[::-1])
    if reverse[::-1] != forward:
        raise ValueError("order changed the reading")
    variants = [row.pop("expressions") for row in forward]
    if expected != forward:
        raise ValueError("changed owner, arithmetic or unit path")
    return variants, dict(forward=first, reverse=repeat)


def capture(histories):
    start = perf_counter()
    frozen()
    base = previous.capture(histories)
    before = sha256(worker.BINARY.read_bytes()).hexdigest()
    if before != base["costs"]["binary_sha256"]:
        raise ValueError("changed reader")
    import action_evidence
    lines, _, _ = action_evidence.encode(histories)
    if digest(lines) != base["evidence"]["wire"]:
        raise ValueError("input drift")
    variants, clocks = compare(lines,base["evidence"]["records"]["request"])
    if sha256(worker.BINARY.read_bytes()).hexdigest() != before:
        raise ValueError("changed reader")
    evidence = dict(weights=PIN, base=base.pop("evidence"), expressions=variants)
    return dict(evidence=evidence, semantic_sha256=digest(evidence), inquiry=base["inquiry"],
                raw_sha256=base["raw_sha256"], costs=dict(base=base["costs"], modes=clocks,
                all_seconds=perf_counter()-start))
