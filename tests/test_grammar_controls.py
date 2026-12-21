"""Independent checks for the frozen edit contrasts."""

from collections import Counter
from fractions import Fraction
import re
import unittest

from experiments.grammar_controls import pairs


def state(program):
    values = {"rate": Fraction(6), "span": Fraction(12)}
    for field, factor in program:
        values[field] *= Fraction(factor)
    return values["rate"], values["span"]


class GrammarControlsTest(unittest.TestCase):
    def test_word_bags(self):
        controls = list(pairs())
        self.assertEqual(len(controls), 24)
        texts = set()
        bags = set()
        for i, (a, _, b, _) in enumerate(controls):
            with self.subTest(pair=i):
                bag = Counter(re.findall(r"[a-z]+", a.lower()))
                self.assertEqual(bag, Counter(re.findall(r"[a-z]+", b.lower())))
                self.assertEqual(Counter(a.split()), Counter(b.split()))
                texts.update((a, b))
                bags.add(frozenset(bag.items()))
        self.assertEqual(len(texts), 48)
        self.assertEqual(len(bags), 24)

    def test_conflicting_answers(self):
        for i, (_, a, _, b) in enumerate(pairs()):
            with self.subTest(pair=i):
                self.assertNotEqual(a, b)
                self.assertNotEqual(state(a), state(b))
                for program in (a, b):
                    self.assertIsInstance(program, list)
                    self.assertEqual(len({field for field, _ in program}), len(program))
                    for edit in program:
                        self.assertIsInstance(edit, list)
                        field, factor = edit
                        self.assertIn(field, ("rate", "span"))
                        self.assertIn(factor, ("1/2", "2", "3"))

    def test_quantities(self):
        # Both directions start at 6 units per day for 12 days.
        expected = [
            ((12, 12), (6, 24)),
            ((3, 12), (6, 6)),
            ((18, 12), (6, 36)),
            ((3, 12), (6, 6)),
            ((12, 12), (6, 24)),
            ((18, 12), (6, 36)),
            ((3, 12), (12, 12)),
            ((6, 36), (6, 6)),
            ((12, 12), (18, 12)),
            ((6, 36), (6, 6)),
            ((12, 12), (3, 12)),
            ((6, 6), (6, 24)),
            ((3, 24), (12, 6)),
            ((3, 36), (18, 6)),
            ((12, 36), (18, 24)),
            ((12, 6), (3, 24)),
            ((12, 6), (3, 24)),
            ((18, 6), (3, 36)),
            ((12, 12), (6, 6)),
            ((3, 12), (6, 36)),
            ((6, 24), (18, 12)),
            ((18, 12), (6, 6)),
            ((6, 12), (12, 12)),
            ((6, 6), (6, 12)),
        ]
        self.assertEqual([(state(a), state(b)) for _, a, _, b in pairs()], expected)
