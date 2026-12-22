"""Invented tokens only. These tests don't depend on evidence files or model weights."""

from importlib.util import find_spec
import unittest
from unittest.mock import patch

if find_spec("torch"):
    from experiments.owner_replay import joint


@unittest.skipUnless(find_spec("torch"), "Optional Torch readers")
class Joint(unittest.TestCase):
    lines = ("Bo jar ferns 1", "Bo jar bits 4", "Jill jar ferns 2",
             "Jill jar bits 4", "Clouds.")

    def setUp(self):
        self.enterContext(patch.object(joint, "rarity", return_value={}))
        self.model = joint.reader(classify=lambda lines: [True]*len(lines))

    def test_follow_up_reads_text_without_the_branch_number(self):
        for order in (self.lines, self.lines[::-1]):
            self.assertEqual(self.model(order, "jar ferns?").action, "ask")
            self.assertEqual(self.model(order, "jar bits?").action, 4)
            self.assertEqual(self.model(order, "Bo jar ferns?").action, 1)
            pending = ("jar ferns?", "ASK")
            for text, value in (("Jill.", 2), ("Bo", 1), ("Neither", "refuse"), ("Jill or Bo", "refuse")):
                self.assertEqual(self.model(order, text, pending).action, value)

    def test_rejections_and_missing(self):
        ask = "jar ferns?"
        examples = [
            (self.lines[1:], "one unknown"),
            ((*self.lines, "Jo jar ferns 3"), "third owner"),
            ((*self.lines, "Jill jar ferns 3"), "conflict"),
        ]
        for prefix, expected in examples:
            self.assertEqual(self.model(prefix, ask).decision.reason, expected)
        model = joint.reader(classify=lambda lines: [False]*len(lines))
        self.assertEqual(model(self.lines, ask).action, "missing")

    def test_no_cover_or_excess_input_declines(self):
        for q in ("jar", "jar ferns bits", "jar ferns " * 40):
            self.assertIsNone(self.model(self.lines, q).action)
        self.assertIsNone(self.model(self.lines + ("45 55",), "jar ferns?").action)
        self.assertIsNone(self.model(self.lines + ("6"*100,), "jar ferns?").action)
        for text in ("Bo " * 32, "Bo " + "6"*13):
            self.assertIsNone(self.model(self.lines, text, ("jar ferns?", "ASK")).action)
            self.assertIsNone(self.model(self.lines, "jar ferns? " + text).action)

    def test_no_assumption_about_item_position(self):
        rows = (self.lines[2], self.lines[1], self.lines[3], self.lines[0], self.lines[4])
        self.assertEqual(self.model(rows, "Jill jar ferns?").action, 2)
