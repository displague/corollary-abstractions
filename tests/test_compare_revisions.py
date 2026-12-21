"""Replay invariants without local weights, training or network."""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
if importlib.util.find_spec("torch") is None:
    raise unittest.SkipTest("comparison requires PyTorch")

import compare_revisions as study
import natural_rules
from natural_chat import Conversation


class ComparisonTests(unittest.TestCase):
    def test_persisted_labels_and_local_evidence(self):
        self.assertEqual(study.verdict(None, "unclear", "unavailable"), "unavailable")
        report = json.loads(study.REPORT.read_bytes())["cases"]
        capture = json.loads(study.CAPTURE.read_bytes())
        blind = json.loads((study.SAMPLES / "blind.json").read_bytes())
        for key, text, target, start in study.cases():
            row = report[key]
            self.assertEqual((row["text"], row["target"]), (text, target))
            self.assertEqual(row["blind"], blind[key[0]][int(key[1:])-1])
            self.assertEqual(study.check_local(capture[key], text, start), row["offers"]["local"])
            with self.assertRaises(ValueError):
                study.check_local(capture[key], text + "!", start)
        self.assertEqual(len(report), 48)
        for baseline in ("first", "last"):
            self.assertEqual(Counter(study.verdict(r["offers"][baseline], r["target"])
                                     for r in report.values()), {"right": 16, "wrong": 32})

    def test_same_product_does_not_mean_same_input(self):
        s = Conversation(natural_rules)
        start = ("What happens to voltage if current doubles and resistance doubles?",
                 "voltage", {"current": 2, "resistance": 2}, 4, {"current": 2, "resistance": 2})
        result, _ = study.chat(s, "Undo the current", "resistance", start)
        self.assertEqual(s.steps[-1].factor, 2)
        self.assertEqual(result, "wrong_direct")

    def test_confirm_and_reject(self):
        for target, outcome in (("width", "confirmed"), ("length", "wrong_offer")):
            s = Conversation(natural_rules)
            result, _ = study.chat(s, "Actually the width is fixed, it has to fit through a gate.",
                                   target, study.START[2])
            self.assertEqual(result, outcome)
            self.assertEqual(s.steps[-1].factor, 2 if target == "width" else 6)
            self.assertIsNone(s.pending)
