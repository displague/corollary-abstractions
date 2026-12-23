"""ADR 0097 scoring fixtures. No public questions, saved models or downloads."""
from fractions import Fraction
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class QuestionContrastsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]/"experiments"), *sys.path]):
            import question_contrasts
        cls.q = question_contrasts

    def row(self, numbers, target, answer):
        body = "I see " + " and ".join(map(str, numbers)) + "."
        sample = self.q.reader.prepare(body+" How many?")
        return self.q.families.Row(sample, self.q.families.parse(body).words, Fraction(answer), target)

    def test_full_denominator_invalid_and_incidental_number(self):
        rows = [self.row([2, 3, 6], (2, 0, 1), 6),
                self.row([2, 3, 8], (1, 2, 0), 6),
                self.row([7, 5, 4], (1, 0, 1), 2),
                self.row([4, 5, 8], None, 9),
                self.row([2, 5, 4], None, 3)]
        # Multiplication also produces 6 on the second problem.
        choices = [[2, 0, 1], (2, 0, 1), (3, 0, 1), (0, 0, 1), None]
        result = self.q.score(rows, [[0, 1]], iter(choices))
        self.assertEqual(result["public"], dict(total=5, right=3, wrong=0, unscored=2))
        self.assertEqual((result["bound"]["total"], result["bound"]["unscored"]), (3, 1))
        self.assertEqual((result["matched"]["total"], result["matched"]["incidental"]), (2, 1))
        self.assertEqual(result["groups"], dict(total=1, exact=0, numeric=1))
        self.assertEqual(result["pairs"]["operation_and_pair"], result["groups"])
        self.assertEqual(result, self.q.score(rows, [[0, 1]], choices))

    def test_reversed_arguments_and_strict_complete_groups(self):
        rows = [self.row([3, 12, 8], (3, 1, 0), 4),
                self.row([24, 6, 8], (3, 0, 1), 4),
                self.row([5, 9, 3], (3, 1, 2), 3),
                self.row([4, 8, 2], (1, 1, 0), 4)]
        choices = [r.target for r in rows]
        choices[-1] = (1, 0, 1)
        result = self.q.score(rows, [[0, 1, 2, 3]], choices)
        bound = result["bound"]
        self.assertEqual((bound["operation"], bound["unordered"], bound["ordered"], bound["exact"]),
                         (4, 4, 3, 3))
        self.assertEqual(bound["reverse_subtract"], dict(total=1, exact=0))
        self.assertEqual(bound["reverse_divide"], dict(total=1, exact=1))
        self.assertEqual(result["public"]["wrong"], 1)
        self.assertEqual(result["groups"], dict(total=1, exact=0, numeric=0))
        pairs = result["pairs"]
        self.assertEqual(pairs["direction"], dict(total=1, exact=1, numeric=1))
        self.assertEqual(pairs["pair"], dict(total=2, exact=2, numeric=2))
        self.assertEqual(pairs["operation"], dict(total=2, exact=0, numeric=0))
        self.assertEqual(pairs["operation_and_pair"], dict(total=1, exact=0, numeric=0))

    def test_invalid_rosters_and_alignment(self):
        rows = [self.row([3, 12], (3, 1, 0), 4), self.row([24, 6], (3, 0, 1), 4),
                self.row([8, 3], None, 11)]
        good = [r.target for r in rows]
        for choices in (good[:-1], good+[None], [(0, 1, 0), None, None], [(1, 0, 2), None, None]):
            with self.assertRaises(ValueError):
                self.q.score(rows, [[0, 1]], choices)
        for groups in ([[0, 1], [0, 1]], [[0]], [[0, 2]], [[0, 1, 3]]):
            with self.assertRaises(ValueError):
                self.q.score(rows, groups, good)

    def test_fixed_controls_use_only_first_two_and_break_ties_in_order(self):
        samples = [self.row(values, None, 0).sample for values in ([3, 8, 12], [9, 4, 10], [3, 3, 1])]
        fixed = self.q.controls(samples)
        self.assertEqual(fixed["absolute"], [(1, 1, 0), (1, 0, 1), (1, 0, 1)])
        for kind, choice in zip(("sum", "subtract", "reversed"), ((0, 0, 1), (1, 0, 1), (1, 1, 0))):
            self.assertEqual(fixed[kind], [choice]*3)

    def test_decode_count_skips_negative_and_nonintegral_but_accepts_zero(self):
        samples = [self.row(values, None, 0).sample for values in ([3, 8], [9, 4], [3, 3], [8, 4])]
        torch = self.q.torch
        scores = torch.full((4, 4, 2, 2), -torch.inf)
        scores[:3, 1, 0, 1] = 3.
        scores[:3, 3, 1, 0] = 2.
        scores[:3, 0, 0, 1] = 1.
        raw, count = self.q.decode(samples, scores)
        self.assertEqual(raw, [(1, 0, 1)]*3 + [None])
        self.assertEqual(count, [(0, 0, 1), (1, 0, 1), (1, 0, 1), None])
        with self.assertRaises(ValueError):
            self.q.decode(samples, scores[1:])
        scores[0, 1, 0, 1] = torch.nan
        with self.assertRaises(ValueError):
            self.q.decode(samples, scores)

    def test_batch_check_detects_inconsistent_decisions(self):
        torch = self.q.torch

        class PositionSensitive:
            arm = "shape"
            vocab = {"<num>": 2}

            def __call__(self, *inputs):
                scores = torch.full((2, 4, 2, 2), -torch.inf)
                scores[0, 1, 0, 1] = scores[1, 1, 1, 0] = 1.
                return scores

            def predict_many(self, samples):
                return iter([(1, 0, 1), (1, 1, 0)])

        samples = [self.row(values, None, 0).sample for values in ([3, 8], [9, 4])]
        _, _, effects = self.q.decisions(PositionSensitive(), samples)
        self.assertEqual(effects, dict(repeated_inputs=1, repeated_rows=2, inconsistent=1,
                                       changed_on_reversal=2))


if __name__ == "__main__":
    unittest.main()
