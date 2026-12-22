"""Synthetic scoring checks. No readers, held-out questions or benchmark data."""

from fractions import Fraction
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    from requested_score import fresh, public, validate


CASES = (
    ("a", "The tubs hold 4 and 24 liters. What's their combined capacity?", (0, 0, 1), 28),
    ("b", "The tubs hold 4 and 24 liters. What's the difference?", (1, 1, 0), 20),
    ("c", "I have 3 looms, 20 spools and 5 bobbins per loom. How many bobbins?", (2, 0, 2), 15),
    ("d", "I have 3 looms, 20 spools and 5 bins. How many spools per bin if equal?", (3, 1, 2), 4),
    ("e", "I rented 3 looms for 4 days. What was the cost?", None, None),
    ("f", "I bought 2 tubs on day 7. How big are they?", None, None),
    ("g", "I spent 3 coins on 2 items. What did I buy?", None, None),
)
PAIRS = (("a", "b"), ("c", "d"))
PROGRAMS = {k: p for k, _, p, _ in CASES}
ANSWERS = {k: a for k, _, _, a in CASES}


class FreshScoringTests(unittest.TestCase):
    def test_complete_program_can_be_withheld(self):
        row = fresh(CASES, PAIRS, PROGRAMS, dict(ANSWERS, c="Unknown"))
        self.assertEqual((row["total"], row["proposed"], row["answered"]), (4, 4, 3))
        self.assertEqual((row["right"], row["wrong"], row["abstain"]), (3, 0, 1))
        self.assertEqual((row["exact"], row["pair_exact"], row["pair_numeric"]), (4, 2, 1))
        self.assertEqual((row["reversed"], row["reversed_exact"]), (1, 1))
        self.assertEqual(row["explicit_unknown"], 1)

    def test_swapped_arguments_wrong_operation_and_false_control_zero(self):
        programs = dict(PROGRAMS, b=(1, 0, 1), d=(2, 1, 2), e=(0, 0, 1))
        values = dict(ANSWERS, b="-20", c=None, d=100, e="0", f="underdetermined")
        row = fresh(CASES, PAIRS, programs, values)
        self.assertEqual((row["op"], row["operands"], row["unordered"]), (3, 3, 4))
        self.assertEqual((row["swapped"], row["reversed_exact"], row["exact"]), (1, 0, 2))
        self.assertEqual((row["right"], row["wrong"], row["abstain"]), (1, 2, 1))
        self.assertEqual((row["controls"], row["control_proposed"], row["false_numbers"]), (3, 1, 1))
        self.assertEqual((row["control_unknown"], row["control_silent"]), (1, 1))

    def test_number_only_control_cannot_finish_a_pair(self):
        programs = dict(PROGRAMS, b=PROGRAMS["a"], d=PROGRAMS["c"])
        values = dict(ANSWERS, b=ANSWERS["a"], d=ANSWERS["c"])
        row = fresh(CASES, PAIRS, programs, values)
        self.assertEqual((row["right"], row["exact"], row["pairs"]), (2, 2, 2))
        self.assertEqual((row["pair_numeric"], row["pair_exact"]), (0, 0))

    def test_unobserved_programs_differ_from_observed_abstentions(self):
        row = fresh(CASES, PAIRS, None, dict(ANSWERS, a="28.0", b=Fraction(20)))
        self.assertEqual((row["right"], row["pair_numeric"]), (4, 2))
        for metric in ("proposed", "op", "operands", "exact", "pair_exact", "control_proposed"):
            self.assertIsNone(row[metric])
        withheld = fresh(CASES, PAIRS, dict.fromkeys(ANSWERS), dict.fromkeys(ANSWERS))
        self.assertEqual((withheld["proposed"], withheld["exact"], withheld["abstain"]), (0, 0, 4))

    def test_reject_stale_gold_same_answer_unbound_mentions_and_hidden_dozen(self):
        for raw, program, gold in (
            ("A dozen tubs of 4 and 24 liters", (0, 0, 1), 16),
            ("4 and 24 liters", (0, 0, 1), 27),
            ("4 and 24 liters", (0, 1, 0), 28),
            ("4 and 24 liters", (2, 1, 0), 96),
            ("4 and 24 liters", (0, 0, 2), 28),
            ("4 and 24 liters", (1, 1, 0), 20),
            ("24 and 4 liters", (0, 0, 1), 28),
            ("4 and 24 liters", None, 28),
            ("4 and 24 liters", (0, 0, 1), None),
        ):
            with self.subTest(raw=raw, program=program, gold=gold), self.assertRaises(ValueError):
                validate((("a", raw, program, gold), *CASES[1:]), PAIRS)

    def test_partition_and_prediction_coverage_are_strict(self):
        for pairs in (PAIRS[:1], PAIRS+PAIRS, (("a", "a"),), PAIRS+(("e", "f"),)):
            with self.assertRaises(ValueError):
                validate(CASES, pairs)
        with self.assertRaises(ValueError):
            validate(CASES+CASES[:1], PAIRS)
        with self.assertRaises(ValueError):
            fresh(CASES, PAIRS, None, {"a": 28})
        with self.assertRaises(ValueError):
            fresh(CASES, PAIRS, dict(PROGRAMS, extra=None), ANSWERS)


class PublicScoringTests(unittest.TestCase):
    def test_exact_fractions_and_all_rows_including_abstentions(self):
        rows = [("unused", Fraction(x)) for x in ("0", "1/2", "1/3", "-3", "0", "-3")]
        values = ["0", "0.5", "0.3333333333333333", "unknown", None, -3]
        programs = [(0, 0, 1)]*3 + [None]*3
        self.assertEqual(public(rows, programs, values),
                         dict(total=6, answered=4, right=3, wrong=1, abstain=2,
                              explicit_unknown=1, proposed=3))
        self.assertIsNone(public(rows, None, values)["proposed"])

    def test_bad_alignment_and_nonnumeric_answers_fail_closed(self):
        rows = [("unused", Fraction(1))]
        for programs, values in ((None, []), ([], [1]), (None, [1, 2]), (None, [True]),
                                 (None, ["true"]), (None, ["1/0"]), (None, ["I see 1"])):
            with self.subTest(programs=programs, values=values), self.assertRaises(ValueError):
                public(rows, programs, values)


if __name__ == "__main__":
    unittest.main()
