"""Cheap checks on the current-turn training contrasts. No datasets or fitting."""
from collections import Counter, defaultdict
import unittest

from experiments.asking_lessons import KINDS, lessons
from experiments.event_roles import tokens


def minimum_errors(rows, view):
    grouped = defaultdict(Counter)
    for _, positive, negative in rows:
        for label, words in enumerate((negative, positive)):
            grouped[view(words)][label] += 1
    return sum(min(counts[0], counts[1]) for counts in grouped.values())


class AskingLessons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.examples = list(lessons())
        # For ASCII these are inventory_reader tokens with a strict <96
        # length check. Keep the tests independent of Torch.
        cls.rows = [(kind, tokens(a.lower()), tokens(b.lower())) for kind, a, b in cls.examples]

    def test_balanced_repeatable_and_prefix_stable(self):
        self.assertEqual(self.examples, list(lessons()))
        self.assertEqual(self.examples[:37], list(lessons(37)))
        self.assertEqual(Counter(k for k, _, _ in self.rows), {kind: 120 for kind in KINDS})
        self.assertEqual(len(self.rows), 1440)

    def test_same_literal_positions_and_terminal_marks(self):
        def digits(words):
            return [(j, w) for j, w in enumerate(words) if w.isdigit()]

        def ending(words):
            return "" if words[-1].isalnum() else words[-1]

        for _, a, b in self.rows:
            self.assertTrue(a and b)
            self.assertNotEqual(a, b)
            self.assertEqual(digits(a), digits(b))
            self.assertEqual(ending(a), ending(b))
            self.assertEqual("?" in a, "?" in b)
        self.assertEqual(Counter(len(digits(a)) for _, a, _ in self.rows), {0: 480, 1: 120, 2: 840})

    def test_order_matters_even_after_masking_magnitudes(self):
        def masked(words):
            return tuple("#" if w.isdigit() else w for w in words)

        self.assertEqual(minimum_errors(self.rows, masked), 0)
        self.assertEqual(minimum_errors(self.rows, lambda w: tuple(sorted(masked(w)))), 480)
        self.assertGreater(minimum_errors(self.rows, len), 1000)

    def test_competing_requests_can_come_first_or_last(self):
        for kind, live in (("quote", "my"), ("assignment", "could"),
                           ("negation", "please"), ("retraction", "please")):
            rows = [(a, b) for k, a, b in self.rows if k == kind]
            self.assertTrue(all(Counter(a) == Counter(b) for a, b in rows))
            self.assertEqual({a[0] == live for a, _ in rows if not any(w.isdigit() for w in a)},
                             {False, True})
