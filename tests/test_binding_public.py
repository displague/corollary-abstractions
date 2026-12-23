"""Binding evaluation on invented histories, with no checkpoints or data downloads."""
from fractions import Fraction
from importlib.util import find_spec
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments import binding_public as study


class PanelTests(unittest.TestCase):
    def test_earlier_receipts_are_pinned(self):
        with patch.object(Path, "read_text", return_value="{}"), self.assertRaises(ValueError):
            study.prior("reference")

    def test_order_rotates_and_deltas_exclude_warmup_and_previous_schedule(self):
        methods = study.METHODS
        runs = {k: [] for k in methods}
        panel = SimpleNamespace(infer=SimpleNamespace(calls=31, fallbacks=1, recomputed=3), close=[2])
        order = []

        def session(name, lines):
            order.append(name)
            if name in study.POOLED:
                panel.infer.calls += 3
                if name == "joint":
                    panel.infer.fallbacks += 1
                    panel.infer.recomputed += 3
                if name == "full":
                    panel.close[0] += 1
            return dict(decisions=[None, dict(pairs=3)])

        def run(fn):
            return study.capture({m: m for m in methods}, {"full": panel}, fn, runs, [["a", "b"]])

        expected = dict(calls=15, fallbacks=1, recomputed=3, batches=5, close=1)
        self.assertEqual(run(session)["full"], expected)
        self.assertEqual(run(session)["full"], expected)
        self.assertEqual(order, list(methods+methods[1:]+methods[:1]))
        with self.assertRaises(ValueError):
            run(lambda name, lines: dict(decisions=[None, dict(pairs=1)]))


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class CrossedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]/"experiments"), *sys.path]):
            import turn_cross
        cls.cross = turn_cross

    def setUp(self):
        self.pairs = [["Jae cut 2 oak, 3 ash and 7 elm.", "Oak plus ash?"],
                      ["Jae cut 4 oak, 5 ash and 8 elm.", "Ash plus elm?"],
                      ["I saw 9 hens, 6 quail and 7 ducks.", "Hens and quail?"],
                      ["There were 2 foals.", "Which herd?"]]
        self.labels = list(map(Fraction, (5, 13, 15, 2)))
        keys = [(0, 0, 1), (0, 1, 2), (0, 0, 1), None]
        self.targets = [SimpleNamespace(body=self.cross.parse(body).words, answer=answer, target=key)
                        for (body, _), answer, key in zip(self.pairs, self.labels, keys, strict=True)]
        self.cases, self.order = self.cross.schedule(self.pairs)
        self.assertEqual(self.cases, [(0, 1)])
        self.runs = {name: [self.row(i, j, name) for i, j in self.order] for name in study.METHODS}
        scores = study.public.score(self.runs["wide"][:4], self.pairs, self.labels,
                                    fallback=self.cross.trial.grade.FALLBACK)
        choices = {(i, j): keys[0] if i != 3 else None for i, j in self.order}
        crossed = self.cross.compare(self.cases, self.pairs, self.targets, choices)
        crossed["decisions"] = study.public.history.digest(list(choices.values()))
        self.prior = dict(width=dict(results=dict(turn=dict(public=scores, evidence=dict(exact=2)))),
                          cross=dict(methods=dict(turn=crossed)))

    def row(self, i, j, name):
        body, question = self.pairs[i][0], self.pairs[j][1]
        slots = (1, 2) if name != "wide" and j in (1, 2) else (0, 1)
        answer, step, trace = "No", None, None
        if i != 3:
            values = self.cross.parse(body).values
            total = sum(values[k] for k in slots)
            answer = str(total)
            trace = dict(distance=1, prior=True, source=body, slots=slots, op="add", total=total)
            step = dict(stage="program", distance=1, allowed=True, pair=slots, choice=(0, *slots), outcome="selected")
        return dict(input=study.public.history.digest([body, question]), replies=["5" if i == 1 else "OK", answer],
                    traces=[None, trace], decisions=[None, step], ns=1_000_000*(1 if i == j else 20))

    def evaluate(self):
        with patch.object(study, "prior", side_effect=self.prior.get), \
                patch.object(self.cross.wide.equations, "public_rows", return_value=(self.targets, {})):
            return study.evaluate(self.pairs, self.labels, self.cases, self.order, self.runs)

    def test_all_diagonal_rows_and_independent_crossed_timing(self):
        reports = self.evaluate()
        self.assertEqual(set(reports), set(study.METHODS))
        result = reports["full"]
        self.assertEqual(result["public"]["outcomes"], "ccwu")
        self.assertEqual(result["public"]["first_numbers"], 1)
        self.assertEqual(result["public"]["correct_without_early_number"], 1)
        self.assertEqual(result["public"]["timing"]["seconds"], .004)
        self.assertEqual(result["crossed"]["timing"]["seconds"], .04)
        self.assertEqual(result["crossed"]["contrasts"]["operands"]["exact"], 1)
        self.assertEqual(reports["wide"]["crossed"]["contrasts"]["operands"]["exact"], 0)
        self.assertEqual(result["total"]["stages"], dict(exact=2, operands=1, no_memory_program=1))
        self.assertEqual(result["routes"], dict(executed=3, no_candidate=1))
        self.assertEqual(result["selection"]["multiple"]["correct"], 2)
        self.assertEqual(result["selection"]["crossed"]["operands"]["exact"], 1)
        self.assertEqual(result["change"], dict(gained=1, lost=1, new_wrong=1, exact=2, gained_exact=1))
        self.assertNotIn("Jae", json.dumps(reports))

    def test_right_pair_can_be_withheld_and_cannot_be_changed_during_execution(self):
        row = self.runs["full"][0]
        row["traces"][-1] = None
        row["replies"][-1] = "Unknown"
        row["decisions"][-1].update(stage="no program", choice=None, outcome="missing")
        result = self.evaluate()["full"]
        self.assertEqual(result["selection"]["multiple"]["correct_without_execution"], 1)
        self.assertEqual(result["selection"]["crossed"]["operands"]["exact"], 1)
        self.assertEqual(result["crossed"]["contrasts"]["operands"]["exact"], 0)
        self.runs["full"][1]["decisions"][-1]["pair"] = (0, 1)
        with self.assertRaisesRegex(ValueError, "pair before"):
            self.evaluate()

    def test_changed_original_or_crossed_decisions_cannot_pass(self):
        self.runs["wide"][4] = self.row(0, 1, "full")
        with self.assertRaisesRegex(ValueError, "crossed decisions"):
            self.evaluate()
        self.runs["wide"][1] = self.row(1, 1, "full")
        with self.assertRaisesRegex(ValueError, "Frozen"):
            self.evaluate()

    def test_crossed_rows_require_same_setup_and_exact_addresses(self):
        row = self.runs["full"][4]
        row["replies"][0] = "Some other reaction"
        with self.assertRaisesRegex(ValueError, "setup reply"):
            self.evaluate()
        row["replies"][0] = "OK"
        row["traces"][-1]["slots"] = (0, 1)
        with self.assertRaisesRegex(ValueError, "addresses"):
            self.evaluate()
