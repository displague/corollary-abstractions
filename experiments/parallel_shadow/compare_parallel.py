"""Offline evidence checker. Never launches tests or issues release eligibility."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re

TIP = "591f721e043893a0d9cc7a7b31165debcfd13954"
ROSTER = "921ce5b0ef8afcb90247d67d29a82f342696f73c2fd64ca20751eb205c02ff41"
TRACE = "852067c8bc936eb94c6ecf5028468197eec016a7ac1d2f3e3c8fafb57911624f"
STANDALONE = "test_write_stage.ValidationAndDeltaTests.test_every_matcher_summary_key_is_gated"
ROLLBACK = "test_write_stage.AcceptedWriteApplicationTests.test_receipt_failure_rolls_the_application_back"
CASES = {
    "test_write_stage.AcceptedWriteApplicationTests.test_acceptance_never_executes_candidate_code",
    "test_write_stage.MaliciousPathTests.test_absolute_or_traversing_corpus_cannot_escape_scratch",
    *("test_write_stage.WorkingTreeIntegrityTests.test_candidate_code_targeting_"
      + name + "_never_executes" for name in ("prover", "root", "schema", "scripts")),
}
GLOBALS = ["ingested_verdict_rule_errors", "inferential_link_errors", "scope_errors",
           "verified_by_errors", "verdict_ledger_errors"]
FALLBACK_REASON = "trusted implementation changed"
FALLBACK_POSITIONS = {13, 15, 17, 20, 23, 25, 27, 29, 32, 36, 37, 38, 40, 42, 44, 45, 46, 48, 49, 51, 52}
SIGNATURE_FIELDS = ("status", "stdout_sha256", "stderr_sha256")


def require(value, message):
    if not value:
        raise ValueError(message)


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def digest(rows):
    return sha256("".join(name + "\tok\n" for name in rows).encode()).hexdigest()


def canonical_hash(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def plan(reference):
    classes = {}
    for test in reference["rows"]:
        classes.setdefault(test.rsplit(".", 1)[0], []).append(test)
    weight = {key: sum(reference["trace"][test].count("delta") for test in tests)
              for key, tests in classes.items()}
    groups = [set(), set()]
    totals = [[0, 0], [0, 0]]
    for key in sorted(classes, key=lambda k: (-weight[k], -len(classes[k]), k)):
        index = min(range(2), key=lambda i: (totals[i], i))
        groups[index].update(classes[key])
        totals[index][0] += weight[key]
        totals[index][1] += len(classes[key])
    return [[test for test in reference["rows"] if test in group] for group in groups]


def check_event(event, name):
    require(set(event) == {"name", "accepted", "payload", "injected", "raised", "readback"}, "receipt fields")
    require(valid_hash(event["name"]) and valid_hash(event["payload"]), "receipt hash")
    require(type(event["accepted"]) is bool and event["injected"] is (name == ROLLBACK), "receipt flags")
    if name == ROLLBACK and event["accepted"]:
        require(event["raised"] == "OSError" and event["readback"] is None, "rollback failure")
    else:
        require(event["raised"] is None and event["readback"] == event["payload"], "readback")


def check_reference(reference):
    rows = reference["rows"]
    require(reference["tip"] == TIP and reference["order"] == "forward" and reference["verdict"] == "passed", "reference identity")
    require(valid_hash(reference["checkout_sha256"]) and len(rows) == len(set(rows)) == 103
            and reference["tests"] == reference["successes"] == 103 and reference["skipped"] == 0
            and digest(rows) == reference["sha256"] == reference["execution_sha256"] == ROSTER, "reference roster")
    require(canonical_hash(reference["trace"]) == TRACE, "reference trace")
    require(reference["loads"] == reference["reports"] == 117 and reference["deltas"] == 58, "reference counts")
    require(set(rows) == set(reference["trace"]) == set(reference["report_hashes"]) == set(reference["receipts"]), "reference coverage")
    for name in rows:
        events = reference["trace"][name]
        pair = ["load", "report"]
        comparison = ["delta", *pair, *pair, "return"]
        require(events == (pair if name == STANDALONE else comparison * events.count("delta")), "reference sequence")
        reports, receipts = reference["report_hashes"][name], reference["receipts"][name]
        require(len(reports) == events.count("report") and all(map(valid_hash, reports)), "reference reports")
        if name == ROLLBACK:
            require([r["accepted"] for r in receipts] == [False, True], "rollback roster")
        for event in receipts:
            check_event(event, name)
    require(sum(map(len, reference["receipts"].values())) == reference["receipt_calls"] == 135, "reference receipt count")


def positive_seconds(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def check_validation_reference(samples):
    require(len(samples) == 69, "historical validation count")
    for position, sample in enumerate(samples):
        check_validation_mode(sample, position)
        require(positive_seconds(sample.get("matched_seconds")), "historical cold comparison missing")
        require(type(sample["status"]) is int and all(valid_hash(sample[k]) for k in SIGNATURE_FIELDS[1:]),
                "historical validation signature")


def check_validation_mode(sample, position):
    if position in FALLBACK_POSITIONS:
        require(sample.get("fallback") == FALLBACK_REASON and sample["global_order"] == []
                and sample["calls"] == {"source_guard": 1, "runtime_source_guard": 1}
                and positive_seconds(sample.get("fallback_seconds")), f"fallback evidence at position {position}")
    else:
        require("fallback" not in sample and "fallback_seconds" not in sample and sample["global_order"] == GLOBALS
                and all(sample["calls"].get(k) == 1 for k in GLOBALS)
                and all(sample["calls"].get(k) == 1 for k in ("source_guard", "runtime_source_guard")),
                f"internal validation evidence at position {position}")
        calls = sample["calls"]
        local = ("minimal_schema_errors", "jsonschema_errors")
        allowed = {*GLOBALS, "source_guard", "runtime_source_guard", "read", "parse", "hits", "misses",
                   *local, *(name + "_reused" for name in local)}
        require(set(calls) <= allowed and all(type(value) is int and value > 0 for value in calls.values())
                and calls.get("read") == calls.get("parse") == 29,
                f"internal validation read/parse evidence at position {position}")
        hits, misses = calls.get("hits", 0), calls.get("misses", 0)
        require(hits + misses == 28 and all(calls.get(name, 0) == misses and calls.get(name + "_reused", 0) == hits
                                          for name in local), f"internal local-check coverage at position {position}")


def check_sample(sample, expected, position, *, paired=True):
    check_validation_mode(sample, position)
    require(not any(k.startswith("incomplete_") for k in sample), "incomplete validation sample")
    require(positive_seconds(sample.get("matched_seconds")) if paired else "matched_seconds" not in sample, "cold comparison mode")
    require(type(sample["status"]) is int and all(valid_hash(sample[k]) for k in SIGNATURE_FIELDS[1:]), "validation signature")
    require(sample.get("raised") == ("Refusal" if sample["status"] else None), "unexpected validation exception")
    arms = ("guarded",) + (("cold",) if paired else ()) + (("fallback_cold",) if position in FALLBACK_POSITIONS else ())
    require(set(sample).intersection({"guarded", "cold", "fallback_cold"}) == set(arms), "validation arm roster")
    for arm in arms:
        stream = sample[arm]
        for name in ("stdout", "stderr"):
            require(isinstance(stream[name], str) and sha256(stream[name].encode()).hexdigest() == stream[name + "_sha256"], "raw validation stream changed")
            require(stream[name] == sample["guarded"][name], "raw cold validation difference")
        require(all(sample[field] == stream[field] for field in SIGNATURE_FIELDS), "validation stream signature changed")
    require(all(sample[field] == expected[field] for field in SIGNATURE_FIELDS), f"historical validation difference at position {position}")


# The two processes have separate native caches. Pin each worker's
# operations and call distribution from the pilot, then test new runs.
WORK = (
    (7658, 2712, 2436, 56, 1566, "af6ed7fa0742146254c4a11787fb14b7c46fabcdd81c76de164ec9aea1a9e9f3"),
    (7661, 2712, 2441, 58, 1542, "cc1ddc7a85ab049c57621e1d82d25d7c1e1cc8dca47145662e83d32bbc10c8f5"),
)


def work(shard):
    calls = tuple(shard[k] for k in ("native_calls", "native_above", "native_single"))
    require(all(type(v) is int and v >= 0 for v in calls), "native operation counters")
    roster = canonical_hash({key: len(rows) for key, rows in shard["validation"].items()})
    return (*calls, shard["calls"]["parsed"], shard["calls"]["reused"], roster)


def compare(reference, shards, source_manifest, validation_reference, *, paired=True):
    check_reference(reference)
    check_validation_reference(validation_reference)
    require(len(shards) == 2, "need exactly two shards")
    require(isinstance(source_manifest, dict) and source_manifest
            and all(isinstance(k, str) and valid_hash(v) for k, v in source_manifest.items()), "frozen source manifest")
    groups = plan(reference)
    counters = Counter()
    seen_paths = set()
    changed = set()
    validation_by_test = {}
    for index, shard in enumerate(shards):
        rows = groups[index]
        require(shard["tip"] == TIP and shard["verdict"] == "passed", "shard identity")
        require(shard["paired"] is paired, "shard validation mode")
        require(shard["sources_before"] == shard["sources_after"] == source_manifest, "source drift")
        for key in ("checkout_sha256", "temp_sha256"):
            value = shard[key]
            require(valid_hash(value) and value not in seen_paths, "missing or shared child path")
            seen_paths.add(value)
        require(shard["rows"] == rows and shard["execution_sha256"] == digest(rows), "shard roster")
        require(shard["tests"] == shard["successes"] == len(rows) and all(shard[k] == 0 for k in ("skipped", "errors", "failures", "expected_failures", "unexpected_successes")), "shard outcomes")
        for field in ("trace", "report_hashes", "receipts", "validation"):
            require(set(shard[field]) == set(rows), "shard coverage: " + field)
        for field in ("trace", "report_hashes"):
            require(shard[field] == {name: reference[field][name] for name in rows}, "shard evidence: " + field)
        loads = sum(x.count("load") for x in shard["trace"].values())
        reports = sum(x.count("report") for x in shard["trace"].values())
        deltas = sum(x.count("delta") for x in shard["trace"].values())
        require(shard["loads"] == loads == shard["reports"] == reports and shard["deltas"] == deltas, "shard matcher counters")
        require(set(shard["calls"]) == {"parsed", "reused"} and all(type(v) is int and v > 0 for v in shard["calls"].values()), "cache counters")
        require(work(shard) == WORK[index], "native work or per-test validation roster drift")
        counters.update({name: shard[name] for name in ("native_calls", "native_above", "native_single")})
        counters.update(shard["calls"])
        counters.update(loads=loads, reports=reports, deltas=deltas)
        for name in rows:
            actual, expected = shard["receipts"][name], reference["receipts"][name]
            require(len(actual) == len(expected), "receipt roster: " + name)
            for ordinal, (after, before) in enumerate(zip(actual, expected, strict=True)):
                check_event(after, name)
                differences = {k for k in before if before[k] != after[k]}
                if differences:
                    require(name in CASES and ordinal == 0 and differences == {"name", "payload", "readback"}, "unexpected receipt difference: " + name)
                    changed.add(name)
                counters.update(receipts=1, readbacks=int(after["payload"] == after["readback"]))
            for ordinal, sample in enumerate(shard["validation"][name]):
                require(sample["test"] == name and sample["ordinal"] == ordinal, "sample order")
                counters.update(validations=1)
            validation_by_test[name] = shard["validation"][name]
        require(shard["validation_calls"] == sum(map(len, shard["validation"].values())), "untracked validation")
    require(len(shards) == 2 and changed == CASES, "missing shard or unexplained receipt contrast")
    require(counters["loads"] == counters["reports"] == 117 and counters["deltas"] == 58
            and counters["parsed"] + counters["reused"] == 3222 and counters["receipts"] == 135
            and counters["readbacks"] == 134 and counters["validations"] == 69, "merged totals")
    actual_samples = [sample for name in reference["rows"] for sample in validation_by_test[name]]
    for position, (sample, expected) in enumerate(zip(actual_samples, validation_reference, strict=True)):
        check_sample(sample, expected, position, paired=paired)
    counters.update(validation_fallbacks=len(FALLBACK_POSITIONS), validation_internal=69-len(FALLBACK_POSITIONS),
                    cold_subprocesses=(69 if paired else 0)+len(FALLBACK_POSITIONS))
    return {"verdict": "offline evidence comparison passed", "tests": 103,
            "ordered_sha256": digest(reference["rows"]), "counts": dict(counters),
            "changed_path_receipts": sorted(changed), "paired": paired, "release_eligibility": False}


def read_pinned(path, pin):
    raw = Path(path).read_bytes()
    require(sha256(raw).hexdigest() == pin, f"wrong file hash: {path}")
    return json.loads(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("reference_sha256")
    parser.add_argument("source_manifest", type=Path)
    parser.add_argument("manifest_sha256")
    parser.add_argument("validation_reference", type=Path)
    parser.add_argument("validation_reference_sha256")
    parser.add_argument("shards", type=Path, nargs=2)
    args = parser.parse_args()
    reference = read_pinned(args.reference, args.reference_sha256)
    manifest = read_pinned(args.source_manifest, args.manifest_sha256)
    validation = read_pinned(args.validation_reference, args.validation_reference_sha256)["validation"]
    print(json.dumps(compare(reference, [json.loads(p.read_bytes()) for p in args.shards], manifest, validation), indent=2))


if __name__ == "__main__":
    main()
