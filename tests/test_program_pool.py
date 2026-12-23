"""Directed proposals, abstention, arithmetic ablation and decision boundaries."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch, Mock


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "offline scoring requires Torch")
class ProgramPoolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import program_native
            cls.native = program_native
            cls.pool = program_native.pool

    def test_mask_removes_words_and_edges_without_moving_amounts(self):
        p = self.pool
        sample = p.wide.prepare("6 bells, 2 ropes. 3 bells and ropes?")
        text, start = sample
        hidden, cut = p.hide(sample)
        self.assertEqual(start, cut)
        self.assertEqual(text.words[:start], hidden.words[:start])
        self.assertEqual(text.positions, hidden.positions)
        self.assertEqual(text.values, hidden.values)
        self.assertFalse(set(hidden.words[:start]) & set(hidden.words[start:]) - {p.NUM})
        self.assertEqual(len(set(hidden.words[start:])), len(hidden.words)-start)

    def test_order_direction_and_lucky_number(self):
        p = self.pool
        plans = p.legal((4, 8))
        self.assertEqual([p.plan_id(v) for v in plans.values()],
                         [(0, 0, 1), (1, 1, 0), (2, 0, 1), (3, 1, 0)])
        self.assertEqual(sum(x.execute((2, 2), p.Python) == 4 for x in p.legal((2, 2)).values()), 2)
        self.assertFalse(any(x.op == p.Op.DIVIDE and x.right == 0 for x in p.legal((0, 8)).values()))
        self.assertNotIn((3, 1, 0), [p.plan_id(v) for v in p.legal((3, 8)).values()])

    def test_missing_tie_and_cutoff(self):
        p = self.pool
        plans = p.legal((4, 8))
        scores = p.torch.zeros(3, 401)
        v = p.vote(scores, plans)
        self.assertIsNone(p.winner(v))
        self.assertEqual(p.ranks(v, list(v)[0]), (1, 5))
        tied = self.native.winners(scores, plans)
        scores[:, 400] = 1e-5
        self.assertEqual(self.native.winners(scores, plans), {None})
        self.assertNotEqual(tied, {None})
        self.assertTrue(self.native.close(scores, (4, 8)))
        scores[:, 400] = 10
        v = p.vote(scores, plans)
        self.assertIsNone(p.winner(v))
        self.assertEqual(p.ranks(v, None), (1, 1))
        self.assertFalse(self.native.close(scores, (4, 8)))
        scores[1, 400] = float("nan")
        with self.assertRaises(ValueError):
            p.vote(scores, plans)

    def test_pair_tie_can_hide_under_a_decisive_full_vote(self):
        p = self.pool
        values = (2, 4, 6)
        scores = p.torch.zeros(3, 401)
        scores[:, 1] = 12.
        self.assertIsNotNone(p.winner(p.vote(scores, p.legal(values))))
        self.assertFalse(self.native.close(scores, values[:2]))
        self.assertTrue(self.native.close(scores, values))
        sample = p.wide.prepare("2 bells 4 ropes 6 rings")
        model = Mock(audit=False, retries=0)
        model.native.return_value = scores
        result = self.native.Guarded._scores(model, sample, ())
        self.assertIs(result, model.native.reference.return_value)
        self.assertEqual(model.retries, 1)

    def test_evidence_drift_is_an_error_even_on_a_numeric_hit(self):
        p = self.pool
        c = p.Program(p.Op.ADD, 0, 1)
        menu = p.Menu(0, (2, 2), {c: 1.}, {}, True, True, (0, 1), c)
        row = dict(decisions=[dict(distance=1, allowed=True, stage="program", pair=(0, 1), choice=(0, 0, 1))],
                   traces=[dict(source="2 and 2", distance=1, prior=True, kind="program", op="add",
                                slots=(0, 1), total=4)], replies=["4"], paths=[dict(fallback=True, ask=True)])
        lines = ["2 and 2", "How many?"]
        p.check_step(lines, row, {0: menu})
        key = dict(value=4, op="multiply", slots=[0, 1], source=0)
        self.assertEqual(p.observed(lines, row, key), (4, "memory", False))
        row["decisions"][0]["choice"] = (2, 0, 1)
        with self.assertRaises(ValueError):
            p.check_step(lines, row, {0: menu})
