"""Check the retained replay and exercise the bridge without loading a DLL or checkpoints."""
import ctypes as c
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"
TEXT = "2 pears 3 stones fruit"
PROPOSAL = ("fruit", ((2, "pears"), (3, "stones")))


class ReplayTests(unittest.TestCase):
    def test_retained_votes_and_scores_cover_all_questions(self):
        report = json.loads((ROOT/"results/inventory_native.json").read_bytes())
        prior = json.loads((ROOT/"results/inventory_trial.json").read_bytes())
        self.assertEqual(report["public_sha256"], prior["source"])
        self.assertEqual(report["controls_sha256"], prior["fresh_sha256"])
        seeds = {"11", "23", "47"}
        self.assertEqual(report["weights"], {f"words-{s}": prior["weights"][f"words-{s}"]["sha256"]
                                              for s in seeds})
        self.assertEqual(report["tolerance"], 1e-4)
        self.assertEqual(set(report["qualification_max_abs"]), seeds)
        self.assertLessEqual(max(report["qualification_max_abs"].values()), 1e-4)
        for label, questions, proposed in (("public", 250, 177), ("controls", 28, 0)):
            group = report[label]
            self.assertEqual((group["questions"], group["nonempty"]), (questions, proposed))
            self.assertEqual(group["proposal_mismatches"], 0)
            self.assertEqual(set(group["seeds"]), seeds)
            for row in group["seeds"].values():
                self.assertEqual(row["eligible"], questions)
                self.assertLessEqual(row["max_abs"], 1e-4)
                for key in ("skipped", "retries", "vote_mismatches", "raw_gate_mismatches",
                            "raw_tag_mismatches"):
                    self.assertEqual(row[key], 0)
        self.assertEqual(len(report["warm_rounds"]), 3)
        for row in report["warm_rounds"]:
            self.assertEqual((row["questions"], row["calls"], row["retries"]), (278, 834, 0))
            for arm in ("torch", "rust"):
                self.assertGreater(row[arm]["median_us"], 0)
                self.assertGreaterEqual(row[arm]["p95_us"], row[arm]["median_us"])
        synthetic = report["synthetic"]
        self.assertEqual((synthetic["rows"], synthetic["lengths"], synthetic["forced_retries"]),
                         (515, 96, 3))
        self.assertLessEqual(synthetic["max_abs"], 1e-4)


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class NativeTests(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inventory_native as n
        self.n = n
        torch = n.torch
        # A nonconstant three-channel path. Count, unknown, known map to
        # tags 1, 2, 3. A valid proposal lets us distinguish retry from refusal.
        with torch.random.fork_rng(devices=[]), torch.no_grad():
            model = n.reader.Reader({"fruit": 3}, False, 11).eval()
            for p in model.parameters():
                p.zero_()
            for i in range(1, 4):
                model.embedding.weight[i, i] = 1.
                model.input.weight[i, i, 2] = 1.
                model.tags.weight[i, i, 0] = 1.
            model.good.bias[1] = 1.
        self.model = model
        self.loader = self.enterContext(patch.object(n.c, "CDLL"))
        self.call = self.loader.return_value.corollary_inventory_v1
        self.call.side_effect = self.scores

    def scores(self, weights, ids):
        row = self.n.Scores()
        if weights is None or ids is None or not ids[0]:
            row.status = 1
        else:
            row.good[1] = 1.
            for i, token in enumerate(ids):
                if token:
                    row.tags[i][token] = 1.
        return row

    def test_layout_and_packed_convolution_channels(self):
        n = self.n
        self.assertEqual([c.sizeof(t) for t in (n.Weights, n.Input, n.Scores)], [54412, 192, 1548])
        packed = n._pack(self.model)
        self.assertEqual(packed.rows, 4)
        self.assertEqual(packed.embedding[3][3], 1.)
        self.assertEqual(packed.body[(3*5+2)*24+3], 1.)
        self.assertEqual(packed.body[-101], 1.)
        self.assertEqual(packed.body[-100+3*24+3], 1.)
        self.assertFalse(any(bytes(packed.embedding)[4*12*4:]))
        self.loader.assert_not_called()

    def test_reject_malformed_model_before_library_load(self):
        n = self.n
        with self.assertRaises(ValueError):
            n.qualify(self.model.train(), __file__)
        self.model.eval()
        for vocab in ({"x": True}, {"x": 4}, {1: 3}, {"x": 3, "y": 4},
                      {str(i): i+3 for i in range(513)}):
            with patch.object(self.model, "vocab", vocab), self.assertRaises(ValueError):
                n.qualify(self.model, __file__)
        with patch.object(self.model.layers[1], "dilation", (1,)), self.assertRaises(ValueError):
            n.qualify(self.model, __file__)
        with n.torch.no_grad():
            for bad in (float("nan"), float("inf"), -65.):
                self.model.tags.bias[0] = bad
                with self.assertRaises(ValueError):
                    n.qualify(self.model, __file__)
            self.model.tags.bias[0] = 0.
        with self.assertRaises(ValueError):
            n.qualify(self.model.double(), __file__)
        self.loader.assert_not_called()

    def test_validate_ids_before_narrowing_or_ffi(self):
        n = self.n
        fit = n.qualify(self.model, __file__)
        self.call.reset_mock()
        for bad in ([], [1]*95, [1]*97, [0]*96, [1, 0]+[1]*94,
                    *([x]+[1]*95 for x in (4, -1, 65537, True, 1.0))):
            with self.assertRaises(ValueError):
                fit.logits(bad)
        for raw in (None, "", "1 pear", "2 pears 3 café", "2 3 "+"x"*600, "1 "*97):
            self.assertIsNone(fit.predict(raw))
        self.assertEqual((fit.calls, fit.fallbacks), (0, 0))
        self.call.assert_not_called()

    def test_str_subclasses_preserve_the_original_reading(self):
        class Message(str):
            pass

        raw = Message(TEXT)
        fit = self.n.qualify(self.model, __file__)
        self.assertEqual(self.model.predict(raw), PROPOSAL)
        self.assertEqual(fit.predict(raw), PROPOSAL)
        self.assertEqual((fit.calls, fit.fallbacks), (1, 0))

    def test_local_and_global_hooks_rejected_even_when_probes_would_match(self):
        module = self.n.torch.nn.modules.module
        for register in (self.model.register_forward_hook, self.model.layers[1].register_forward_hook,
                         self.model.tags.register_forward_pre_hook, self.model.layers.register_forward_hook,
                         module.register_module_forward_hook, module.register_module_forward_pre_hook):
            with self.subTest(hook=register), register(lambda *args: None), self.assertRaises(ValueError):
                self.n.qualify(self.model, __file__)
        self.loader.assert_not_called()

    def test_changed_call_paths_and_hidden_children_rejected_before_load(self):
        m = self.model
        for obj, name in ((m, "predict"), (m, "forward"), (m.good, "_call_impl"),
                          (m.input, "_conv_forward"), (m.layers[0], "forward"),
                          (m.tags, "_compiled_call_impl"), (type(m), "forward"),
                          (type(m), "predict"), (type(m.layers), "__iter__"),
                          (type(m.embedding), "__call__"), (type(m.input), "forward")):
            with (self.subTest(method=name), patch.object(obj, name, lambda *args: None),
                  self.assertRaises(ValueError)):
                self.n.qualify(m, __file__)
        m.layers[0].add_module("extra", self.n.torch.nn.Identity().eval())
        with self.assertRaises(ValueError):
            self.n.qualify(m, __file__)
        del m.layers[0].extra
        m.good.register_buffer("extra", self.n.torch.zeros(1), persistent=False)
        with self.assertRaises(ValueError):
            self.n.qualify(m, __file__)
        self.loader.assert_not_called()

    def test_qualification_detects_padding_drift_and_missing_rejection(self):
        def drift(w, ids):
            scores = self.scores(w, ids)
            scores.tags[-1][0] += .001
            return scores

        self.call.side_effect = drift
        with self.assertRaisesRegex(ValueError, "score error"):
            self.n.qualify(self.model, __file__)
        self.call.side_effect = lambda *args: self.n.Scores()
        with self.assertRaisesRegex(ValueError, "accepted invalid"):
            self.n.qualify(self.model, __file__)

    def test_guard_retries_frozen_copy_on_ties_and_invalid_scores(self):
        fit = self.n.qualify(self.model, __file__)
        self.assertEqual(fit.qualification_error, 0)
        self.assertEqual(self.model.predict(TEXT), PROPOSAL)
        self.assertEqual(fit.predict(TEXT), PROPOSAL)
        self.assertEqual((fit.calls, fit.fallbacks), (1, 0))
        self.model.vocab.clear()
        self.assertIsNone(self.model.predict(TEXT))
        self.call.side_effect = None
        for i, fault in enumerate(("gate", "tag", "close", "status", "nan", "huge"), 1):
            scores = self.scores(fit.weights, self.n.Input(1, 2, 1, 2, 3))
            if fault == "gate":
                scores.good[0] = 1.
            elif fault == "tag":
                scores.tags[1][0] = 1.
            elif fault == "close":
                scores.tags[4][1] = 1.0001
            elif fault == "status":
                scores.status = 1
            elif fault == "nan":
                scores.tags[95][3] = float("nan")
            else:
                scores.good[0] = 1e20
            self.call.return_value = scores
            self.assertEqual(fit.predict(TEXT), PROPOSAL)
            self.assertEqual((fit.calls, fit.fallbacks), (i+1, i))
