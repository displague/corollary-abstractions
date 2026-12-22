"""Synthetic training data checks. No evaluation data, weights or Torch."""

from collections import Counter
from fractions import Fraction
from itertools import combinations
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    from question_worlds import worlds
    from quantity_literals import parse


class QuestionWorldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = list(worlds())

    def test_seeded_and_bounded(self):
        self.assertEqual(len(self.data), 1200)
        self.assertEqual(len({facts for facts, _ in self.data}), 1200)
        self.assertEqual(list(worlds()), self.data)
        self.assertEqual(list(worlds(count=0)), [])
        for seed in (11, 23, 47):
            data = list(worlds(seed, 31))
            self.assertEqual(len(data), 31)
            self.assertNotEqual(data, self.data[:31])
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                list(worlds(count=bad))

    def test_independent_arithmetic_after_clause_shuffle(self):
        orders = Counter()
        for facts, requests in self.data:
            values = parse(facts).values
            self.assertIn(len(values), (2, 3, 4))
            self.assertIsInstance(requests, tuple)
            self.assertEqual(len(requests), 3)
            for question, (op, i, j), answer in requests:
                turn = parse(facts + " " + question)
                self.assertEqual(turn.values, values, (facts, question))
                self.assertIn(op, range(4))
                self.assertIn(i, range(len(values)))
                self.assertIn(j, range(len(values)))
                self.assertNotEqual(i, j)
                if op in (0, 2):
                    self.assertLess(i, j)
                a, b = values[i], values[j]
                self.assertIs(type(answer), int)
                self.assertGreaterEqual(answer, 0)
                self.assertEqual((a+b, a-b, a*b, Fraction(a, b))[op], answer, (facts, question))
                orders[op, i > j] += 1
        for op in (1, 3):
            self.assertGreater(orders[op, False], 300)
            self.assertGreater(orders[op, True], 300)
        self.assertGreater(orders[0, False], 500)
        self.assertGreater(orders[2, False], 500)

    def test_fixed_request_or_fixed_arguments_cannot_solve_the_world(self):
        repeated = unused = changed_pair = same_op = one_word = 0
        for facts, requests in self.data:
            values = parse(facts).values
            repeated += len(set(values)) < len(values)
            questions, programs, answers = zip(*requests, strict=True)
            self.assertEqual(len(set(questions)), 3)
            self.assertEqual(len(set(programs)), 3)
            self.assertEqual(len(set(answers)), 3)
            self.assertGreater(len({op for op, _, _ in programs}), 1)
            pairs = {frozenset((i, j)) for _, i, j in programs}
            changed_pair += len(pairs) > 1
            unused += len(set().union(*pairs)) < len(values)
            contrasts = [(q.split(), r.split()) for (q, (op, i, j), _), (r, (other, k, m), _)
                         in combinations(requests, 2) if op == other and {i, j} != {k, m}]
            same_op += bool(contrasts)
            one_word += any(len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1
                            for a, b in contrasts)
        self.assertGreater(repeated, 100)
        self.assertGreater(unused, 300)
        self.assertGreater(changed_pair, 900)
        self.assertGreater(same_op, 500)
        self.assertGreater(one_word, 250)
