"""Run claim checks on exactly the previous proposals, before reading any keys."""
from hashlib import sha256
from time import perf_counter

import expression_measurement as expression

digest = expression.digest


def compare(lines, records, variants):
    data, forward = expression.run(lines, "claims")
    other, reverse = expression.run(lines[::-1], "claims")
    if data != other[::-1]:
        raise ValueError("claim order dependence")
    decisions = [r.pop("claims") for r in data]
    if [r.pop("expressions") for r in data] != variants or data != records:
        raise ValueError("earlier hypotheses or decisions changed")
    return decisions, dict(forward=forward, reverse=reverse)


def capture(histories):
    import action_evidence
    start = perf_counter()
    sample = expression.capture(histories)
    evidence = sample["evidence"]
    base = evidence["base"]
    lines, _, _ = action_evidence.encode(histories)
    if digest(lines) != base["wire"]:
        raise ValueError("claim input drift")
    decisions, clocks = compare(lines, base["records"]["request"], evidence["expressions"])
    if sha256(expression.worker.BINARY.read_bytes()).hexdigest() != sample["costs"]["base"]["binary_sha256"]:
        raise ValueError("changed executable")
    evidence["claims"] = decisions
    sample["semantic_sha256"] = digest(evidence)
    sample["costs"] = dict(previous=sample["costs"], modes=clocks, all_seconds=perf_counter()-start)
    return sample
