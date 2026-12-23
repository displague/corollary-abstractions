"""Keep opened diagnostic keys aligned with every scored user turn."""
from collections import Counter
from fractions import Fraction
from importlib.util import find_spec
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "writer validators import Torch")
class ProgramCasesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import program_cases
            cls.cases = program_cases

    def test_every_writer_and_prefix_in_original_order(self):
        *prior, (name, prefixes, keys) = self.cases.writers()
        self.assertEqual([(n, len(h)) for n, h, _ in prior],
                         [("one", 24), ("two", 24), ("three", 32), ("four", 40), ("five", 48), ("six", 48)])
        self.assertEqual(Counter(y["intent"] for _, _, rows in prior for y in rows),
                         {"supported": 156, "missing": 60})
        for _, histories, rows in prior:
            for history, row in zip(histories, rows, strict=True):
                if row["source"] is not None:
                    self.assertLess(row["source"], len(history)-1)
        self.assertEqual(name, "seven")
        self.assertEqual(prefixes[1::2], self.cases.asking_score.capture.histories())
        self.assertEqual(prefixes[::2], [pair[:1] for pair in prefixes[1::2]])
        self.assertEqual(Counter(y["intent"] for y in keys), {"supported": 28, "missing": 4, "none": 64})
        self.assertEqual(sum(y["source"] == len(h)-1 for h, y in zip(prefixes, keys, strict=True)), 12)

    def test_only_sums_and_products_change_orientation(self):
        history = ["I held 2 pins and found 8.", "What is the difference?"]
        row = dict(source=0, op="subtract", slots=[1, 0], value=6, reason="difference")
        for op, value, order in (("add", 10, [0, 1]), ("multiply", 16, [0, 1]),
                                 ("subtract", 6, [1, 0]), ("divide", 4, [1, 0])):
            key = self.cases.writer_key(history, dict(row, op=op, value=value))
            self.assertEqual(key["slots"], order)
        for change in (dict(source=-1), dict(source=2), dict(source=False), dict(source=1),
                       dict(value=5), dict(intent="none"), dict(slots=[0, 1]), dict(slots=[True, 0]),
                       dict(slots=[1, 1]), dict(slots=[2, 0]), dict(slots=[-1, 0])):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.cases.writer_key(history, dict(row, **change))

    def test_public_keeps_numeric_answers_without_a_source_program(self):
        cases = self.cases
        body = "I bought 7 pins and 2 hats."

        def key(question, target, answer):
            sample = cases.question_families.reader.prepare(body+" "+question)
            row = cases.question_families.Row(sample, cases.parse(body).words, answer, target)
            return cases.public_key([body, question], answer, row)

        self.assertEqual(key("How many purchases?", (0, 0, 1), Fraction(9)),
                         dict(intent="supported", value=Fraction(9), source=0, op="add",
                              slots=[0, 1], reason="source"))
        for question, target, number, reason in (
                ("How many items with 3 more hats?", None, Fraction(12), "uncertified"),
                ("How many pins with 3 more pins?", (0, 0, 2), Fraction(10), "question_operand")):
            self.assertEqual(key(question, target, number), dict(intent="unbound", value=number,
                                                                 source=None, op="none", slots=[], reason=reason))
        for target, number in (((0, 0, 3), 10), ((1, 0, 1), 6), ((0, 1, 0), 9)):
            with self.assertRaises(ValueError):
                key("How many purchases?", target, Fraction(number))
        question = "How many purchases?"
        sample = cases.question_families.reader.prepare(body+" "+question)
        with self.assertRaises(ValueError):
            cases.public_key(["I bought 6 pins and 3 hats.", question], Fraction(9),
                             cases.question_families.Row(sample, cases.parse(body).words, Fraction(9), (0, 0, 1)))

    @unittest.skipUnless(os.environ.get("COROLLARY_SLOW_TESTS") == "1"
                         and (ROOT.parent/"data_sources/archives/public-chat/SVAMP.json").is_file(),
                         "requires local SVAMP and COROLLARY_SLOW_TESTS=1")
    def test_complete_public_archive(self):
        *writers, (name, pairs, keys) = self.cases.groups()
        self.assertEqual((len(writers), name, len(pairs)), (7, "public", 1000))
        self.assertEqual(Counter(y["reason"] for y in keys),
                         {"source": 730, "uncertified": 245, "question_operand": 25})
        self.assertTrue(all(type(y["value"]) is Fraction for y in keys))
