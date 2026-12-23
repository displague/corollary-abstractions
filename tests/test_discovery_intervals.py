"""Synthetic-only tests for the external discovery observer audit."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import json
import tempfile
import unittest

from experiments.discovery_intervals import analyze, digest


LAUNCH = datetime(2026, 1, 1, tzinfo=timezone.utc)
FIRST = b"test_a (test_alpha.Example.test_a) ... ok\r\n"
SECOND = b"test_b (test_beta.Example.test_b) ... skipped 'synthetic'\r\n"
THIRD = b"test_c (test_gamma.Example.test_c) ... ok\r\n"
SUMMARY = b"\r\n----------------------------------------------------------------------\r\nRan 3 tests in 18.000s\r\n\r\nOK (skipped=1)\r\n"
RAW = FIRST + SECOND + THIRD + SUMMARY


def stamp(seconds):
    return (LAUNCH + timedelta(seconds=seconds)).isoformat()


def sample(time, delta, offset, seen, terminal=False, drift=0):
    return [stamp(time + drift), time, delta, offset, seen, terminal]


class DiscoveryIntervalsTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        run = {"tip": "1" * 40, "pid": 123, "start": stamp(0)}
        self.write_json("run.json", run)
        self.done = {**run, "exit": 0, "end_utc": stamp(20)}
        for name, data in (("suite.err", RAW), ("suite.out", b"debug\n")):
            self.write_stream(name, data)
        self.samples = [sample(1, None, 0, 0),
                        sample(5, 2, len(FIRST), 1),
                        sample(13, 2, len(FIRST + SECOND), 2),
                        sample(17, 2, len(FIRST + SECOND + THIRD), 3),
                        sample(21, 2, len(RAW), 3, True)]
        self.write_arrival()

    def write_json(self, name, payload):
        (self.root / name).write_text(json.dumps(payload), encoding="utf-8")

    def write_stream(self, name, data):
        (self.root / name).write_bytes(data)
        self.done[name] = {"bytes": len(data), "sha256": digest(data)}
        self.write_json("done.json", self.done)

    def write_arrival(self):
        (self.root / "arrival.jsonl").write_text("".join(json.dumps(row) + "\n" for row in self.samples), encoding="utf-8")

    def test_bounds_and_order(self):
        result = analyze(self.root)
        self.assertEqual(result["launch_to_exit_s"], 20)
        self.assertEqual((result["ok"], result["skipped"]), (2, 1))
        alpha, beta, gamma = result["modules"]
        self.assertEqual([row["module"] for row in result["modules"]], ["test_alpha", "test_beta", "test_gamma"])
        self.assertEqual(alpha["first_start_s"], (2.748, 5))
        self.assertEqual(alpha["lower_s"], 5.748)
        self.assertEqual(alpha["upper_s"], 10.252)
        self.assertEqual(beta["status_sha256"], digest(b"test_beta.Example.test_b\tskipped\n"))
        self.assertEqual(gamma["next_start_or_exit_s"], (20, 20))
        self.assertFalse(alpha["ambiguous"])

    def test_simultaneous_arrivals_and_unknown_first_poll(self):
        self.samples = [sample(13, None, len(FIRST + SECOND), 2),
                        sample(17, 2, len(FIRST + SECOND + THIRD), 3),
                        sample(21, 2, len(RAW), 3, True)]
        self.write_arrival()
        first, second, _ = analyze(self.root)["modules"]
        self.assertEqual(first["first_start_s"], (None, 13))
        self.assertTrue(first["ambiguous"])
        self.assertIsNone(first["lower_s"])
        self.assertIsNone(first["upper_s"])
        self.assertTrue(second["ambiguous"])
        self.samples.insert(0, sample(1, None, 0, 0))
        self.samples[1][2] = 2
        self.write_arrival()
        first = analyze(self.root)["modules"][0]
        self.assertEqual(first["lower_s"], 0)
        self.assertGreater(first["upper_s"], 0)
        self.assertTrue(first["ambiguous"])

    def test_clock_drift(self):
        self.samples[2][0] = stamp(14)
        self.write_arrival()
        with self.assertRaisesRegex(ValueError, "drift"):
            analyze(self.root)

    def test_stale_terminal_and_wrong_prefix_count(self):
        self.samples[-1][3] -= 1
        self.write_arrival()
        with self.assertRaisesRegex(ValueError, "stale terminal"):
            analyze(self.root)
        self.samples[-1][3] += 1
        self.samples[2][4] = 1
        self.write_arrival()
        with self.assertRaisesRegex(ValueError, "raw bytes"):
            analyze(self.root)

    def test_missing_terminal_or_truncated_final_line(self):
        self.samples.pop()
        self.write_arrival()
        with self.assertRaisesRegex(ValueError, "terminal"):
            analyze(self.root)
        with (self.root / "arrival.jsonl").open("ab") as stream:
            stream.write(b"[")
        with self.assertRaisesRegex(ValueError, "incomplete final"):
            analyze(self.root)

    def test_stream_receipt_and_malformed_outcome(self):
        (self.root / "suite.out").write_bytes(b"drift\n")
        with self.assertRaisesRegex(ValueError, "receipt mismatch"):
            analyze(self.root)
        self.write_stream("suite.out", b"debug\n")
        self.write_stream("suite.err", RAW.replace(b" ... ok", b" ... FAIL", 1))
        with self.assertRaisesRegex(ValueError, "non-green"):
            analyze(self.root)

    def test_summary_drift(self):
        self.write_stream("suite.err", RAW.replace(b"Ran 3 tests", b"Ran 4 tests"))
        with self.assertRaisesRegex(ValueError, "summary test count"):
            analyze(self.root)

    def test_partial_header(self):
        self.samples.insert(1, sample(3, 2, 12, 0))
        self.write_arrival()
        self.assertEqual(analyze(self.root)["ok"], 2)


if __name__ == "__main__":
    unittest.main()
