"""Offline tests for the paired arithmetic fallback. No external weights required."""
from dataclasses import FrozenInstanceError
from importlib.util import find_spec
import json
from pathlib import Path
import unittest
from unittest.mock import patch


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class PairedArithmetic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from experiments import paired_arithmetic as arithmetic
        cls.a = arithmetic

    def logits(self):
        return self.a.torch.full((3, self.a.roles.MISSING+1), -50.)

    def test_only_bound_executable_programs_can_win(self):
        a = self.a
        scores = self.logits()
        for i, plan in a._programs(2):
            if plan.op == a.Op.DIVIDE:
                scores[:, i] = 10.
            if plan.op == a.Op.SUBTRACT and plan.left == 0:
                scores[:, i] = 6.
        scores[:, 0] = 100.  # repeated address
        scores[:, 2] = 100.  # third address absent
        scores[:, 1] = 2.    # addition
        # Neither division of 3 and 8 is exact. Permit a signed subtraction separately.
        self.assertEqual(a._vote(scores, (3, 8), signed=False), (11, a.Program(a.Op.ADD, 0, 1)))
        self.assertEqual(a._vote(scores, (3, 8), signed=True), (-5, a.Program(a.Op.SUBTRACT, 0, 1)))
        scores[:, 3*a.roles.SLOTS**2+1] = 100.
        self.assertEqual(a._vote(scores, (8, 0), signed=False),
                         (0, a.Program(a.Op.DIVIDE, 1, 0)))
        self.assertEqual(a._vote(scores, (8, 2), signed=False),
                         (4, a.Program(a.Op.DIVIDE, 0, 1)))

    def test_normalize_each_reader_before_voting_and_keep_missing(self):
        a = self.a
        scores = self.logits()
        scores[:, 1] = 0.
        scores[:, -1] = a.torch.tensor([4., 4., -20.])
        # Raw logit averaging chooses addition. Mean probability chooses MISSING.
        self.assertEqual(a._vote(scores, (1, 2), signed=True), ("missing", None))
        scores[:, -1] = 0.
        self.assertEqual(a._vote(scores, (1, 2), signed=True), (None, None))
        scores[0, 1] = float("nan")
        self.assertEqual(a._vote(scores, (1, 2), signed=False), (None, None))

    def test_abstention_is_silent_in_chat_but_counted_by_the_scorer(self):
        panel = self.a.build("difference")
        with patch.object(type(panel), "_decide", return_value=("missing", None)):
            self.assertIsNone(panel("I have 9 pens and 4 books."))
            self.assertEqual(panel.infer("I have 9 pens and 4 books."), ("missing", None))
            self.assertEqual(panel.infer("I have 9 pens."), (None, None))

    def test_difference_is_immutable_and_uses_the_first_two_positions(self):
        with patch.object(self.a.sources, "records", side_effect=AssertionError("no learned fits")):
            panel = self.a.build("difference")
            reply = panel("We counted 2, then 7, then 19.")
        self.assertEqual((reply.op, reply.slots, reply.value), ("subtract", (1, 0), 5))
        self.assertIn("7 - 2 = 5", reply.basis)
        with self.assertRaises(FrozenInstanceError):
            reply.value = 7
        for raw in ("None", "Only 4", "4.5 or 2", "6/8 or 4", "6 and -2", "2 "*11):
            self.assertIsNone(panel(raw))
        with self.assertRaises(ValueError):
            self.a.build("other")

    def test_identical_results_do_not_combine_competing_programs(self):
        a = self.a
        scores = self.logits()
        scores[:, 1] = 1.
        scores[:, 2*a.roles.SLOTS**2+1] = 1.
        # Addition and multiplication both give four. The program remains ambiguous.
        self.assertEqual(a._vote(scores, (2, 2), signed=True), (None, None))

    def test_every_archived_writer_and_omission_is_retained(self):
        ledger = Path(self.a.__file__).parent/"results/paired_arithmetic.json"
        data = json.loads(ledger.read_bytes())
        self.assertEqual(data["manifest"], self.a.sources.PINS["third"][0])
        self.assertEqual(tuple(data["seeds"]), self.a.roles.SEEDS)
        self.assertEqual(set(data["results"]), set(self.a.MODES))
        for mode, writers in data["results"].items():
            self.assertEqual(set(writers), {"first", "second", "third"})
            for row in writers.values():
                self.assertEqual(row["right"]+row["wrong"]+row["unscored"], 80)
                self.assertEqual(row["correct_numbers"]+row["wrong_numbers"]
                                 +row["missing"]+row["unscored"], 80)
                controls = row["controls"]
                self.assertEqual(controls["total"], 8)
                self.assertEqual(controls["right"]+controls["wrong_numbers"]+controls["unscored"], 8)
                if mode != "signed":
                    self.assertEqual(row["reversals"], 0)
                if mode == "words":
                    self.assertEqual(controls["wrong_numbers"], 7)
