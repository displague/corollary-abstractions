"""Validate the independent evaluation and replay the kept chat replies offline."""

import importlib.util
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from dialogue import Chat

RESULTS = ROOT / "experiments" / "results"


class Evidence(unittest.TestCase):
    def test_untuned_dialogues_are_retained_including_misses(self):
        evidence = json.loads((RESULTS / "walking_followups.json").read_bytes())
        self.assertEqual(len(evidence["development"]), 6)
        self.assertEqual(len(evidence["independent"]), 5)
        for group in evidence.values():
            for case in group:
                self.assertEqual(len(case["turns"]), len(case["replies"]))
                self.assertEqual(len(case["turns"]), len(case["stateless"]))
                self.assertTrue(case["expectation"])
        # Check an actual contrast. Don't lock future chat to its old mistakes.
        sample = evidence["independent"][0]
        self.assertIn("72 miles", sample["replies"][1])
        self.assertNotIn("72 miles", sample["stateless"][1])
        session = Chat(weights=Path("absent.pt"))
        session.reply(sample["turns"][0])
        self.assertIn("72 miles", session.reply(sample["turns"][1]))

    def test_splits_and_error_accounting(self):
        report = json.loads((RESULTS / "rate_grammar.json").read_bytes())
        self.assertEqual(report["train_count"], 12776)
        for split, count in (("fresh", 32), ("pairs", 48)):
            self.assertEqual(report[split]["turns"], count)
            self.assertFalse(report[split]["normalized_overlap"])
            for name, reader in report["readers"].items():
                row = reader[split]
                misses = row["wrong_edit"] + row["false_positive"] + row["missed_edit"]
                self.assertEqual(count, row["state_correct"] + len(set(misses)))
                self.assertEqual(len(misses), len(set(misses)))
                if split == "pairs":
                    self.assertEqual(row["both_correct"],
                                     [i for i in range(1, 25) if not {2*i, 2*i-1}.intersection(misses)])
                    if name.startswith("bag"):
                        self.assertFalse(row["both_correct"])

    @unittest.skipUnless(importlib.util.find_spec("torch"), "optional torch")
    def test_program_labels_and_coordinate_controls(self):
        from compare_rate_grammar import apply, cases, scenario, score, state, target
        report = json.loads((RESULTS / "rate_grammar.json").read_bytes())
        for split, rows in cases().items():
            for row in rows:
                self.assertEqual(target(row["program"]), state(apply(row["program"], scenario().history)))
            replay = score(rows, paired=split == "pairs")
            self.assertEqual(json.loads(json.dumps(replay)), report["readers"]["rules"][split])
        a = target([["rate", "1/2"]])
        b = target([["span", "1/2"]])
        self.assertNotEqual(a, b)
        self.assertEqual(int(a[0])*int(a[3]), int(b[0])*int(b[3]))
