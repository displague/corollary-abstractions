"""Independent synthetic profiles catch partial, bypassed and skewed evidence."""
from copy import deepcopy
from hashlib import sha256
import unittest

from experiments import validation_summary as summary


def fixture():
    rollback = ("test_write_stage.AcceptedWriteApplicationTests."
                "test_receipt_failure_rolls_the_application_back")
    rows = [f"case{i}" for i in range(102)] + [rollback]
    trace = {name: ["report"] for name in rows}
    trace[rows[0]] += ["report"] * 14
    receipts = {name: [] for name in rows}
    event = {"name": "0" * 64, "accepted": False, "payload": "1" * 64,
             "injected": False, "raised": None, "readback": "1" * 64}
    receipts[rows[0]] = [dict(event) for _ in range(133)]
    receipts[rollback] = [dict(event, injected=True),
                          dict(event, injected=True, accepted=True, raised="OSError", readback=None)]
    roster = sha256("".join(name + "\tok\n" for name in rows).encode()).hexdigest()
    replay = {"tip": "2" * 40, "tests": 103, "successes": 103, "sha256": roster,
              "verdict": "passed", "order": "forward", "worker": "GuardedWorker",
              "loads": 117, "reports": 117, "deltas": 58, "receipt_calls": 135,
              "execution_sha256": roster, "checkout_sha256": "3" * 64, "skipped": 0,
              "rows": rows, "trace": trace, "report_hashes": {
                  name: ["4" * 64] * len(trace[name]) for name in rows},
              "calls": {"parsed": 87, "reused": 3135}, "receipts": receipts,
              "seconds": 10, "cpu_seconds": 5, "peak_mib": 4, "read_write_bytes": [100, 100]}
    calls = {"fixture": 103, "fixture_cleanup": 103, "load": 117, "report": 117,
             "validation": 69}
    sources = {"experiments/native_write_trial.py": "a" * 64}
    pins = {**sources, **{name: "b" * 64 for name in summary.SOURCE_FILES}}
    profile = {"baseline_sha256": "c" * 64, "binary_sha256": "d" * 64,
               "native_calls": 7690, "above": 2712, "single": 2441, "changed": ["path case"],
               "calls": calls, "ns": {name: 5 for name in calls}}
    prior = {key: replay[key] for key in summary.REPLAY_KEYS}
    native = {**profile, "original": prior, "trial": dict(prior), "raw_sha256": "e" * 64,
              "common": {key: summary.digest(replay[key]) for key in summary.COMMON_KEYS},
              "sources": sources}
    samples = []
    for i in range(69):
        calls = dict.fromkeys(summary.SOURCE_GUARDS, 1)
        sample = {"status": i % 2, "seconds": 2, "stdout_sha256": "f" * 64,
                  "stderr_sha256": "a" * 64, "calls": calls, "global_order": []}
        if i < 21:
            sample.update(fallback=summary.FALLBACK, fallback_seconds=1)
        else:
            calls.update(dict.fromkeys(summary.GLOBAL_CHECKS, 1))
            calls.update(read=29, parse=29, hits=27, misses=1)
            for name in summary.LOCAL_CHECKS:
                calls[name] = 1
                calls[name + "_reused"] = 27
            sample["global_order"] = list(summary.GLOBAL_CHECKS)
        sample["phases"] = {name: 0.01 for name in calls
                             if name not in ("hits", "misses") and not name.endswith("_reused")}
        samples.append(sample)
    guarded = {**profile, "driver": "native shapes and guarded local validation",
               "actual": replay, "validator_sha256": pins[summary.SOURCE_FILES[0]],
               "validation": samples}
    paired = deepcopy(guarded)
    for sample in paired["validation"]:
        sample["matched_seconds"] = 2
        sample["stdout_sha256"] = "9" * 64
    return paired, guarded, native, pins


class SummaryTests(unittest.TestCase):
    def test_complete_evidence_accepts_different_diagnostic_hashes(self):
        result = summary.summarize(*fixture())
        self.assertEqual(result["paired"]["validation"]["matched_cli_calls"], 69)
        self.assertEqual(result["guarded"]["validation"]["matched_cli_calls"], 0)
        self.assertEqual(result["guarded"]["validation"]["non_fallback_calls"], 48)
        self.assertNotEqual(result["paired"]["validation"]["stdout_digest_roll_sha256"],
                            result["guarded"]["validation"]["stdout_digest_roll_sha256"])

    def test_every_global_check_and_order_required(self):
        for change in ("missing", "duplicate", "reordered"):
            first, second, native, pins = fixture()
            sample = first["validation"][21]
            if change == "missing":
                del sample["calls"][summary.GLOBAL_CHECKS[-1]]
            elif change == "duplicate":
                sample["calls"][summary.GLOBAL_CHECKS[-1]] = 2
            else:
                sample["global_order"].reverse()
            with self.subTest(change=change), self.assertRaises(ValueError):
                summary.summarize(first, second, native, pins)

    def test_incomplete_cli_and_local_checks(self):
        for key in ("matched_seconds", "status", "stdout_sha256", "stderr_sha256"):
            first, second, native, pins = fixture()
            del first["validation"][21][key]
            with self.subTest(key=key), self.assertRaises((KeyError, ValueError)):
                summary.summarize(first, second, native, pins)
        first, second, native, pins = fixture()
        first["validation"][21]["calls"]["jsonschema_errors_reused"] = 26
        with self.assertRaises(ValueError):
            summary.summarize(first, second, native, pins)

    def test_different_status_or_fallback_order_is_rejected(self):
        first, second, native, pins = fixture()
        second["validation"][0]["status"] = 1
        with self.assertRaisesRegex(ValueError, "ordered validation"):
            summary.summarize(first, second, native, pins)
        first, second, native, pins = fixture()
        second["validation"][0], second["validation"][22] = second["validation"][22], second["validation"][0]
        with self.assertRaisesRegex(ValueError, "ordered validation"):
            summary.summarize(first, second, native, pins)

    def test_bypass_and_partial_replay_rejected(self):
        for alteration in (
                lambda p: p["validation"].pop(),
                lambda p: p["actual"]["rows"].pop(),
                lambda p: p["actual"]["report_hashes"]["case0"].pop(),
                lambda p: p["actual"]["receipts"]["case0"].pop(),
                lambda p: p.update(validator_sha256="0" * 64),
                lambda p: p["validation"][0].update(fallback="unexpected"),
                lambda p: p["validation"][0].update(global_order=["unexpected"])):
            first, second, native, pins = fixture()
            alteration(first)
            with self.subTest(alteration=alteration), self.assertRaises(ValueError):
                summary.summarize(first, second, native, pins)

    def test_common_or_implementation_pin_is_required(self):
        first, second, native, pins = fixture()
        native["common"]["trace"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "common evidence"):
            summary.summarize(first, second, native, pins)
        first, second, native, pins = fixture()
        pins["experiments/native_write_trial.py"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "native implementation"):
            summary.summarize(first, second, native, pins)


if __name__ == "__main__":
    unittest.main()
