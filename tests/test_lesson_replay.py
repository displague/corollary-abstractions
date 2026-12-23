"""Compatibility and negative controls for the historical lesson capture."""
from pathlib import Path
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import lesson_replay as replay


class LessonReplayTests(unittest.TestCase):
    def test_saved_json_is_a_single_machine_readable_report(self):
        command = [sys.executable, "-B", "-S", str(replay.HERE.parent/"evaluate.py"), "--saved", "--json"]
        report = json.loads(subprocess.run(command, capture_output=True, check=True).stdout)
        self.assertEqual(report["lessons"]["semantic_sha256"], replay.RESULT)
        self.assertIn("prior_contender", report)

    def test_frozen_results_and_limits(self):
        report = replay.saved()
        data = report["evidence"]
        self.assertEqual(len(data["assemblies"]), 22)
        self.assertEqual(sum(row["all"]["correct"] for row in data["assemblies"].values()), 0)
        self.assertEqual(data["bag_ceiling"]["optimistic"], 160)
        self.assertEqual(data["controls"]["first"]["all"]["correct"], 40)
        self.assertEqual(data["controls"]["graph"]["all"]["correct"], 8)
        self.assertEqual(data["representations"]["pair_counts"]["alias"]
                         ["anonymous_repeated_identity"]["history"], {"different": 32})
        audits = [r["write_audit"] for r in data["assemblies"].values()]
        self.assertEqual(sum(r["counts"].get("unsupported_owner_links", 0) for r in audits), 1056)
        data["assemblies"]["default"]["all"]["correct"] = 1
        report["semantic_sha256"] = replay.digest(data)
        with self.assertRaisesRegex(ValueError, "Changed lesson"):
            replay.validate(report)

    def test_capture_must_be_complete_before_labels(self):
        with patch("lesson_evidence.load", side_effect=AssertionError("premature keys")):
            with self.assertRaisesRegex(ValueError, "capture"):
                replay.grade([], {name: ({},) for name in replay.PROFILES})

    def test_unrepresentable_turn_cannot_split_into_roles(self):
        with self.assertRaisesRegex(ValueError, "message"):
            replay.control_rows([["turn\twith extra field"]])

    def test_control_must_be_stable_under_reversal(self):
        with patch.object(replay, "control_rows", side_effect=[([["1"]], 0), ([["2"]], 0)]):
            with self.assertRaisesRegex(ValueError, "order"):
                replay.controls([["a"]], [])
