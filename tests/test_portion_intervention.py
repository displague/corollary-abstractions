"""Check supplied information stays confined to the final personal question."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "the offline reader imports Torch")
class InterventionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import portion_intervention
            cls.probe = portion_intervention

    def test_no_opening_or_question_literal_or_inferred_remainder(self):
        p = self.probe
        lines = ["64 cookies per 12", "you have 12", "how many for 8"]
        self.assertEqual(p.ledger(lines, (None, 12)), {"assistant": p.chat.Share(12, 2, 0)})
        for n in (64, 8, 52):
            with self.assertRaises(ValueError):
                p.ledger(lines, (n, 12))
        with self.assertRaises(ValueError):
            p.ledger([*lines[:2], "maybe 12", lines[-1]], (None, 12))

    def test_memory_arm_does_not_set_query_target(self):
        p = self.probe
        for who, other in (("user", "assistant"), ("assistant", "user")):
            for arm in ("neither", "memory"):
                self.assertIsNone(p.request(arm, who))
            for arm in ("question", "both"):
                self.assertEqual(p.request(arm, who), who)
            self.assertEqual(p.request("reversed", who), other)
            self.assertEqual(p.request("user", who), "user")
        with self.assertRaises(ValueError):
            p.request("unknown", "assistant")

    def test_crossover_counts_and_preserved_controls(self):
        p = self.probe
        record = json.loads((ROOT/"results/portion_intervention.json").read_bytes())
        grade = json.loads((ROOT/"results/portion_grade.json").read_bytes())
        self.assertEqual(record["capture"], grade["pins"]["portion_dialog"])
        for name, data in record["methods"].items():
            base = grade["methods"][name]["strict"]["codes"]
            self.assertEqual(data["neither"]["codes"], base[:24]+base[-4:])
            self.assertEqual(data["both"]["codes"], "+"*24+"."*4)
            self.assertEqual(data["reversed"]["right"], 0)
            for arm in ("user", "assistant"):
                self.assertEqual(data[arm]["right"], 12)
                self.assertEqual(data[arm]["question_pairs"], 0)
            for trial in data.values():
                self.assertEqual(trial["right"]+trial["wrong"]+trial["unanswered"], 24)
                self.assertEqual(trial["right"], data["neither"]["right"]+trial["gains"]-trial["losses"])
