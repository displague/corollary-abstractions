"""Measure disjoint assignment proposals without access to scoring keys."""
from hashlib import sha256
from time import perf_counter

import claim_measurement as prior

digest = prior.digest


def compare(lines, records, variants, decisions):
    data, forward = prior.expression.run(lines, "reports")
    reverse_data, reverse = prior.expression.run(lines[::-1], "reports")
    if data != reverse_data[::-1]:
        raise ValueError("report order changed proposals")
    reports = [r.pop("reports") for r in data]
    if ([r.pop("claims") for r in data] != decisions or
            [r.pop("expressions") for r in data] != variants or data != records):
        raise ValueError("changed ownership or arithmetic decisions")
    return reports, dict(forward=forward, reverse=reverse)


def capture(histories):
    import action_evidence
    start = perf_counter()
    sample = prior.capture(histories)
    data = sample["evidence"]
    base = data["base"]
    lines, _, _ = action_evidence.encode(histories)
    if digest(lines) != base["wire"]:
        raise ValueError("report input drift")
    reports, clocks = compare(lines, base["records"]["request"], data["expressions"], data["claims"])
    expected = sample["costs"]["previous"]["base"]["binary_sha256"]
    if sha256(prior.expression.worker.BINARY.read_bytes()).hexdigest() != expected:
        raise ValueError("changed reader")
    data["reports"] = reports
    sample["semantic_sha256"] = digest(data)
    sample["costs"] = dict(claims=sample["costs"], modes=clocks, all_seconds=perf_counter()-start)
    return sample
