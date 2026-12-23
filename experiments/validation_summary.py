"""Validate and project paired and unpaired ADR 0165 WRITE profiles.

Accepts raw profiles, the registered native projection and the measured source
checkout. The resulting JSON contains compact evidence and no local paths.
"""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import re


GLOBAL_CHECKS = (
    "ingested_verdict_rule_errors", "inferential_link_errors", "scope_errors",
    "verified_by_errors", "verdict_ledger_errors",
)
LOCAL_CHECKS = ("minimal_schema_errors", "jsonschema_errors")
SOURCE_GUARDS = ("source_guard", "runtime_source_guard")
REPLAY_KEYS = (
    "tip", "tests", "successes", "sha256", "verdict", "order", "worker",
    "loads", "reports", "deltas", "receipt_calls",
)
PROFILE_KEYS = ("baseline_sha256", "binary_sha256", "native_calls", "above",
                "single", "changed", "calls")
COMMON_KEYS = ("rows", "trace", "report_hashes", "calls")
SOURCE_FILES = ("experiments/validation_trial.py", "experiments/validation_write_trial.py")
FALLBACK = "trusted implementation changed"
# The guarded study uses this separately pinned native driver revision.
# Retain the registered ADR 0165 source pin as well as the measured revision.
NATIVE_DRIVER = "experiments/native_write_trial.py"
DRIVER_REVISIONS = {
    "746b17abbda9e34115b0158a3752f5621ceb862f8c19b22d5b97c96347dfab56":
    "2f7233eeabebb95b304acc19a00969e003affb9f049407413fd4498d9d8d4531",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def number(value):
    return type(value) in (float, int) and math.isfinite(value) and value > 0


def prefixes(native, pins):
    require(all(valid_hash(value) for value in pins.values()), "Invalid implementation pin")
    require(set(pins) == set(native["sources"]) | set(SOURCE_FILES), "Missing implementation pin")
    expected = dict(native["sources"])
    if NATIVE_DRIVER in expected:
        expected[NATIVE_DRIVER] = DRIVER_REVISIONS.get(expected[NATIVE_DRIVER], expected[NATIVE_DRIVER])
    require(all(pins[key] == value for key, value in expected.items()),
            "Changed native implementation")
    require(all(native["original"][key] == native["trial"][key] for key in REPLAY_KEYS),
            "Changed historical replay")
    require(all(valid_hash(native[key]) for key in ("raw_sha256", "baseline_sha256", "binary_sha256")),
            "Missing historical raw hashes")
    require(set(native["common"]) == set(COMMON_KEYS) and all(map(valid_hash, native["common"].values())),
            "Incomplete historical common evidence")


def check_profile(profile, native, pins):
    require(profile["driver"] == "native shapes and guarded local validation", "Wrong driver")
    for key in PROFILE_KEYS:
        require(profile[key] == native[key], "Changed historical profile " + key)
    require(profile["validator_sha256"] == pins[SOURCE_FILES[0]], "Changed validator implementation")
    replay = profile["actual"]
    for key in REPLAY_KEYS:
        require(replay[key] == native["trial"][key], "Changed historical replay " + key)
    require(replay["tests"] == replay["successes"] == len(replay["rows"]) == len(set(replay["rows"])) == 103
            and replay["skipped"] == 0 and replay["verdict"] == "passed"
            and replay["loads"] == replay["reports"] == 117 and replay["deltas"] == 58
            and replay["receipt_calls"] == 135, "Incomplete historical roster")
    require(replay["execution_sha256"] == replay["sha256"] ==
            sha256("".join(name + "\tok\n" for name in replay["rows"]).encode()).hexdigest(),
            "Roster digest differs")
    for key in COMMON_KEYS:
        require(digest(replay[key]) == native["common"][key], "Changed common evidence " + key)
    require(set(replay["rows"]) == set(replay["trace"]) == set(replay["report_hashes"])
            == set(replay["receipts"]), "Incomplete evidence roster")
    require(all(len(replay["report_hashes"][name]) == replay["trace"][name].count("report")
                and all(map(valid_hash, replay["report_hashes"][name])) for name in replay["rows"]),
            "Incomplete report evidence")
    events = [event for name in replay["rows"] for event in replay["receipts"][name]]
    require(len(events) == 135, "Incomplete receipts")
    rollback = ("test_write_stage.AcceptedWriteApplicationTests."
                "test_receipt_failure_rolls_the_application_back")
    for name in replay["rows"]:
        if name == rollback:
            require([event["accepted"] for event in replay["receipts"][name]] == [False, True],
                    "Incomplete rollback")
        for event in replay["receipts"][name]:
            require(type(event["accepted"]) is bool and event["injected"] is (name == rollback)
                    and valid_hash(event["name"]) and valid_hash(event["payload"]), "Receipt evidence")
            if name == rollback and event["accepted"]:
                require(event["raised"] == "OSError" and event["readback"] is None, "Rollback failure")
            else:
                require(event["raised"] is None and event["readback"] == event["payload"], "Receipt readback")
    require(sum(event["readback"] == event["payload"] for event in events) == 134, "Missing readbacks")
    require(profile["calls"]["fixture"] == profile["calls"]["fixture_cleanup"] == 103
            and profile["calls"]["load"] == profile["calls"]["report"] == 117
            and profile["calls"]["validation"] == len(profile["validation"]) == 69, "Incomplete profile calls")
    require(valid_hash(replay["checkout_sha256"]), "Missing checkout digest")
    require(set(profile["ns"]) == set(profile["calls"])
            and all(number(value) for value in profile["ns"].values()), "Incomplete clock profile")
    require(all(number(replay[name]) for name in ("seconds", "cpu_seconds", "peak_mib")), "Invalid replay clock")
    require(isinstance(replay["read_write_bytes"], list) and len(replay["read_write_bytes"]) == 2
            and all(type(value) is int and value >= 0 for value in replay["read_write_bytes"]), "Invalid I/O counters")


def check_sample(sample, paired):
    calls = sample["calls"]
    require(all(type(value) is int and value > 0 for value in calls.values()), "Invalid phase count")
    require(all(calls.get(name) == 1 for name in SOURCE_GUARDS), "Missing source guard")
    require(type(sample["status"]) is int and sample["status"] in (0, 1), "Missing validation status")
    require(all(valid_hash(sample[name]) for name in ("stdout_sha256", "stderr_sha256")),
            "Missing full diagnostic digest")
    require(number(sample["seconds"]), "Invalid validation time")
    require(("matched_seconds" in sample) is paired, "Incomplete or unexpected CLI match")
    if paired:
        require(number(sample["matched_seconds"]), "Missing CLI matching time")
    fallback = sample.get("fallback")
    hits, misses = calls.get("hits", 0), calls.get("misses", 0)
    phases = sample["phases"]
    require(all(number(value) for value in phases.values()), "Invalid phase clock")
    if fallback is not None:
        require(fallback == FALLBACK and sample["global_order"] == []
                and set(calls) == set(phases) == set(SOURCE_GUARDS)
                and number(sample["fallback_seconds"]), "Unexpected fallback")
    else:
        require("fallback_seconds" not in sample and sample["global_order"] == list(GLOBAL_CHECKS)
                and all(calls.get(name) == 1 for name in GLOBAL_CHECKS), "Missing fresh global check")
        require(calls.get("read") == calls.get("parse") == hits + misses + 1 == 29
                and all(calls.get(name, 0) == misses and calls.get(name + "_reused", 0) == hits
                        for name in LOCAL_CHECKS), "Incomplete local validation")
        expected_phases = {key for key in calls if key not in ("hits", "misses") and not key.endswith("_reused")}
        require(set(phases) == expected_phases, "Incomplete phase clocks")
    return {"status": sample["status"], "fallback": fallback, "calls": calls,
            "global_order": sample["global_order"]}


def project(profile, paired):
    samples = profile["validation"]
    series = [check_sample(sample, paired) for sample in samples]
    reasons = Counter(s["fallback"] for s in series if s["fallback"])
    require(reasons == {FALLBACK: 21}, "Unexpected fallback frequencies")
    require({s["status"] for s in series} == {0, 1}, "Missing successful or refused validation")
    calls = Counter()
    phases = Counter()
    for sample in samples:
        calls.update(sample["calls"])
        phases.update(sample["phases"])
    require(all(calls[name] == 48 for name in GLOBAL_CHECKS) and calls["hits"] + calls["misses"] == 48 * 28,
            "Incomplete global or local validation coverage")
    actual = profile["actual"]
    summary = {
        "replay": {key: actual[key] for key in (*REPLAY_KEYS, "seconds", "cpu_seconds",
                                                 "peak_mib", "read_write_bytes")},
        "receipt_sha256": digest(actual["receipts"]),
        "validation": {
            "calls": len(samples), "matched_cli_calls": len(samples) if paired else 0,
            "non_fallback_calls": len(samples) - sum(reasons.values()), "fallback_reasons": dict(reasons),
            "per_call_status": [s["status"] for s in series],
            "status_counts": dict(Counter(s["status"] for s in series)),
            "call_evidence_sha256": digest(series),
            "stdout_digest_roll_sha256": digest([s["stdout_sha256"] for s in samples]),
            "stderr_digest_roll_sha256": digest([s["stderr_sha256"] for s in samples]),
            "phase_calls": dict(calls), "phase_seconds": dict(phases),
            "seconds": sum(s["seconds"] for s in samples),
            "fallback_seconds": sum(s.get("fallback_seconds", 0) for s in samples),
        },
        "exclusive_profile_ns": profile["ns"],
    }
    if paired:
        summary["validation"]["matched_cli_seconds"] = sum(s["matched_seconds"] for s in samples)
    return summary, series


def summarize(paired, guarded, native, pins):
    prefixes(native, pins)
    for profile in (paired, guarded):
        check_profile(profile, native, pins)
    require(paired["actual"]["checkout_sha256"] == guarded["actual"]["checkout_sha256"],
            "Different measured checkout")
    first, first_series = project(paired, True)
    second, second_series = project(guarded, False)
    require(first_series == second_series, "Different ordered validation status or call coverage")
    return {
        "common": native["common"], "sources": pins, "native_sources": native["sources"],
        "native_profile": {key: native[key] for key in PROFILE_KEYS},
        "native_original": native["original"], "native_trial": native["trial"],
        "paired": first, "guarded": second,
    }


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paired", type=Path)
    parser.add_argument("guarded", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    files = {"paired": args.paired, "guarded": args.guarded,
             "native": args.root / "experiments/results/native_write_trial.json"}
    raw = {key: path.read_bytes() for key, path in files.items()}
    records = {key: json.loads(value) for key, value in raw.items()}
    sources = {*records["native"]["sources"], *SOURCE_FILES}
    pins = {key: sha256((args.root / key).read_bytes()).hexdigest() for key in sorted(sources)}
    result = summarize(**records, pins=pins)
    result["raw_sha256"] = {key: sha256(value).hexdigest() for key, value in raw.items()}
    result["raw_sha256"].update(native_raw=records["native"]["raw_sha256"],
                                original_raw=records["native"]["baseline_sha256"])
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
