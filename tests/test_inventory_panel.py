"""Exercise panel qualification without local fits, external texts or a DLL."""
import ctypes as c
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


class ReplayTests(unittest.TestCase):
    def test_every_gate_and_active_tag_including_declines(self):
        report = json.loads((ROOT/"results/inventory_panel.json").read_bytes())
        prior = json.loads((ROOT/"results/boundary_counts.json").read_bytes())
        self.assertEqual(report["fits"], prior["fits"])
        self.assertEqual([report["inputs"][k] for k in ("earlier", "later")], prior["inputs"])
        self.assertEqual(report["seeds"], [11, 23, 47])
        self.assertEqual(report["forced_retries"], 6)
        self.assertEqual(report["threads"], 1)
        self.assertEqual(len(report["qualification_max_abs"]), 3)
        self.assertLessEqual(max(report["qualification_max_abs"]), 1e-4)
        roster = {"SVAMP": (1000, 1000), "object_counting": (250, 250),
                  "boolean_expressions": (250, 0), "multistep_arithmetic_two": (250, 250),
                  "controls": (28, 28), "earlier": (120, 81), "later": (108, 70)}
        groups = report["coverage"]
        self.assertEqual(set(groups), set(roster))
        for name, (texts, eligible) in roster.items():
            row = groups[name]
            self.assertEqual((row["texts"], row["eligible"], row["skipped"]),
                             (texts, eligible, texts-eligible))
            self.assertEqual(row["positive_gates"]+row["negative_gates"], eligible*3)
            self.assertEqual(row["mismatches"], 0)
            retries = 5 if name == "SVAMP" else 0
            self.assertEqual(row["rust_retries"], [retries, 0, 0])
            self.assertEqual((row["shared_retries"], row["panel_retries"]), (retries, retries))
        self.assertEqual(sum(r["negative_gates"] for r in groups.values()), 2644)
        self.assertEqual(sum(r["active_tags"] for r in groups.values()), 161475)
        self.assertEqual(sum(r["foreground_tags"] for r in groups.values()), 49641)
        self.assertEqual(len(report["warm_rounds"]), 3)
        for row in report["warm_rounds"]:
            self.assertEqual(set(row), {"torch", "rust", "shared", "panel"})
            for arm in row.values():
                self.assertGreater(arm["median_us"], 0)
                self.assertGreaterEqual(arm["p95_us"], arm["median_us"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class PanelTests(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inventory_panel as panel
        self.p = panel
        self.words = panel.reader.tokens("2 red apples 3 pears")
        self.expected = [(False, [2]*5), (True, [3]*5), (False, [1]*5)]
        torch = panel.torch
        self.models = []
        with torch.random.fork_rng(devices=[]), torch.no_grad():
            for seed, (gate, tags) in zip(panel.reader.SEEDS, self.expected, strict=True):
                model = panel.reader.Reader({"red": 3}, False, seed).eval()
                for param in model.parameters():
                    param.zero_()
                model.tags.bias[tags[0]] = 1.
                model.good.bias[int(gate)] = 1.
                self.models.append(model)
        library = self.enterContext(patch.object(c, "CDLL")).return_value
        library.corollary_inventory_v1.side_effect = self.single
        self.call = library.corollary_inventory_panel_v1
        self.call.side_effect = self.triple

    def single(self, w, x):
        scores = self.p.native.Scores()
        if w is None or x is None or not x[0]:
            scores.status = 1
            return scores
        scores.good[:] = w.body[-102:-100]
        for row in scores.tags:
            row[:] = w.body[-4:]
        return scores

    def triple(self, weights, x):
        # These synthetic networks have zero weights and only final biases.
        result = self.p.Votes()
        if weights is None or x is None or not x[0]:
            result.status = 1
            return result
        n = result.length = sum(bool(i) for i in x)
        for i, w in enumerate(weights):
            gate, tags = w.body[-102:-100], w.body[-4:]
            for scores in gate, tags:
                a, b = sorted(scores)[-2:]
                if not all(abs(v) <= 64 for v in scores) or b-a <= 2e-4:
                    result.status = 1
                    return result
            result.gates[i] = gate.index(max(gate))
            result.tags[i][:n] = [tags.index(max(tags))]*n
        return result

    def test_reject_unaligned_readers_and_wrong_arity(self):
        p = self.p
        for models in (self.models[:2], self.models*2):
            with self.assertRaisesRegex(ValueError, "three"):
                p.qualify(models, __file__)
        for key, change in (("blind", True), ("vocab", {"blue": 3})):
            with patch.object(self.models[2], key, change), self.assertRaisesRegex(ValueError, "share"):
                p.qualify(self.models, __file__)
        self.call.assert_not_called()

    def test_guard_qualification_exercises_close_votes_and_all_three_fits(self):
        p = self.p
        def broken(weights, x):
            result = self.triple(weights, x)
            if weights is not None and x[0]:
                if fault == "guard":
                    result.status = 0
                elif result.length == 95:
                    result.tags[2][94] = 3
            return result

        self.call.side_effect = broken
        for fault, why in (("guard", "unsafe margin"), ("tag", "changed a decision")):
            with self.subTest(fault=fault), self.assertRaisesRegex(ValueError, why):
                p.qualify(self.models, __file__)

    def test_order_and_atomic_frozen_retry_on_invalid_result(self):
        p = self.p
        self.assertEqual(c.sizeof(p.Votes), 296)
        panel = p.qualify(self.models, __file__)
        self.assertEqual((panel.calls, panel.fallbacks), (0, 0))
        self.call.reset_mock()
        self.assertEqual(panel(self.words), self.expected)
        self.call.assert_called_once()
        self.assertEqual(self.call.call_args.args[1][:6], [1, 3, 2, 1, 2, 0])
        with p.torch.no_grad():
            for m in self.models:
                m.vocab.clear()
                m.tags.bias.zero_()
        self.call.side_effect = None
        for i, fault in enumerate(("status", "length", "gate", "tag", "padding", "type", "os"), 1):
            bad = self.triple(*self.call.call_args.args)
            bad.gates[0] = 1  # Even an otherwise legal vote must be discarded.
            if fault == "status":
                bad.status = 1
            elif fault == "length":
                bad.length += 1
            elif fault == "gate":
                bad.gates[2] = 2
            elif fault == "tag":
                bad.tags[1][0] = 4
            elif fault == "padding":
                bad.tags[2][95] = 1
            elif fault == "type":
                bad = None
            else:
                self.call.side_effect = OSError
            self.call.return_value = bad
            self.assertEqual(panel(self.words), self.expected)
            self.assertEqual((panel.calls, panel.fallbacks), (i+1, i))
