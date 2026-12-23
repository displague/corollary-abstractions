"""A correct numerical answer can still have a wrong owner or an unwanted write."""
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "arithmetic readers require Torch")
class PortionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import portion_audit
            cls.audit = portion_audit
            cls.grade = portion_audit.grade
            cls.capture = cls.grade.capture

    def test_reversal_and_overlap_denominators(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            histories = self.capture.pinned(ROOT/"portion_blind.json", self.capture.INPUT)
            keys = self.grade.labels()
            self.assertEqual(len(histories), len(keys))
            self.assertEqual(self.audit.overlap(histories), [[1, 2], [2, 2]])
            result = json.loads((ROOT/"results/portion_audit.json").read_bytes())
            self.assertEqual(result["denominator"], 22)
            for row in result["unseen"].values():
                self.assertEqual(sum(row.values()), 22)
            self.assertEqual(result["ownership"]["ordered"]["right_complete_intact"], 4)
            saved = json.loads((ROOT/"results/portion_grade.json").read_bytes())
            self.assertEqual(saved["pins"], self.grade.PINS)
            self.assertEqual(saved["fits"], self.grade.chat.PIN)
            for data in saved["methods"].values():
                self.assertEqual(data["reviewed"], self.grade.summarize(data["reviewed"]["codes"]))
                self.assertEqual(len(data["reviewed"]["codes"]), 32)
            self.assertEqual(saved["methods"]["ordered"]["exact"], [1, 2, 4, 16, 17, 23])

    def test_wrong_owner_or_unbound_slot_prevents_exact_credit(self):
        share = dict(amount=8, turn=2, slot=0)
        end = dict(path={"portion": ["ask_user", []]}, state={"shares": {"assistant": share}})
        row = {"turns": [{}, {}, end]}
        key = dict(owner="user", amount=8)
        lines = ["Whole", "I keep 8", "Mine?"]
        self.assertFalse(self.grade.valid_share(lines, row, key))
        end["state"]["shares"]["user"] = share
        self.assertTrue(self.grade.valid_share(lines, row, key))
        for change in (dict(turn=3), dict(slot=1), dict(amount=4)):
            end["state"]["shares"]["user"] = dict(share, **change)
            with self.assertRaises(ValueError):
                self.grade.valid_share(lines, row, key)

    def test_spurious_assignment_does_not_vanish_when_scoring_one(self):
        final = dict(reply="2", state=dict(shares={"user": {"amount": 8}, "assistant": {"amount": 28}},
                                          problem="intact", source="a", output="b"))
        stats = self.audit.ownership([{"turns": [final]}], [dict(owner="user", kind="share", amount=8, eggs=2)],
                                     [[8, None]])
        self.assertEqual((stats["right"], stats["spurious"], stats["right_complete_intact"]), (1, 1, 0))
        with self.assertRaises(ValueError):
            self.audit.ownership([{"turns": [final]}], [dict(owner="user", kind="share", amount=8, eggs=2)],
                                 [[4, None]])

    def test_intercepted_message_still_counts_towards_source_position(self):
        chat = self.grade.chat
        prior = type("Counter", (), {"turn": 1})()
        session = object.__new__(chat.Trial)
        session.problems = prior
        with patch.object(chat.asking_chat.Trial, "reply", return_value="Explanation"):
            self.assertEqual(session.reply("Why?"), "Explanation")
        self.assertEqual(prior.turn, 2)

    @unittest.skipUnless(os.environ.get("COROLLARY_SLOW_TESTS") == "1"
                         and (ROOT/"results/portion-fits").is_dir(), "requires frozen action panel")
    def test_frozen_panel_rebuild_and_changed_receipt(self):
        fit = self.grade.chat.fit
        record = json.loads((ROOT/"results/portion_fit.json").read_bytes())
        folder = ROOT/"results/portion-fits"
        self.assertEqual(len(fit.load(folder, record)), 6)
        record["weights"]["ordered-11"]["bytes"] += 1
        with self.assertRaises(ValueError):
            fit.load(folder, record)
