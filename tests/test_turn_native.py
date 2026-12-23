"""Qualification and injected faults for CPU operation inference. No model files or DLL."""
import ctypes as c
from importlib.util import find_spec
from math import log
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class TurnNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import turn_native
        cls.t = turn_native

    def setUp(self):
        t = self.t
        self.models = []
        with t.torch.random.fork_rng(devices=[]), t.torch.no_grad():
            for i in range(3):
                m = t.fit.Reader({"cab": 2, "van": 3}).eval()
                for p in m.parameters():
                    p.zero_()
                m.head[2].bias[i % 2] = 2.
                m.head[2].bias[2+i] = 5.-i
                self.models.append(m)
        self.expected = [m.head[2].bias.tolist() for m in self.models]
        self.data = next(t.probes(4, [3]))
        self.load = self.enterContext(patch.object(c, "CDLL"))
        self.call = self.load.return_value.corollary_turn_v1
        self.call.side_effect = self.bias_only

    def bias_only(self, weights, x):
        out = self.t.Scores()
        if weights is None or x is None or not x.length:
            out.status = 1
        else:
            out.length = x.length
            for row, w in zip(out.logits, weights, strict=True):
                row[:] = w.body[-8:]
        return out

    def test_typed_native_and_qualification_lengths(self):
        t = self.t
        self.assertEqual(c.sizeof(t.Scores), 104)
        typed = t.typed(self.models)
        self.load.assert_not_called()
        self.assertEqual(typed(self.data), self.expected)
        rust = t.qualify(self.models, __file__)
        self.assertEqual(rust.qualification_errors, (0., 0., 0.))
        self.assertEqual([args.args[1].length for args in self.call.call_args_list[2:]], list(t.PROBES))
        self.assertEqual(rust(*self.data), self.expected)
        self.assertEqual((rust.calls, rust.fallbacks), (1, 0))
        x = self.call.call_args.args[1]
        ids, flags = self.data
        self.assertEqual(x.ids[:], ids+[0]*93)
        self.assertEqual(x.flags[:], sum(flags, [])+[0.]*(6*93))

    def test_wrong_models_and_late_probe_drift_fail_qualification(self):
        t = self.t
        for models in ([], self.models[:2], self.models*2):
            with self.assertRaises(ValueError):
                t.qualify(models, __file__)
        last = self.models[-1]
        for layer, key, value in ((last, "vocab", {"cab": 3, "van": 2}),
                                  (last, "vocab", {"cab": 1, "van": 2}),
                                  (last.lexical, "max_norm", 1.),
                                  (last.local, "padding", (1,)), (last.context, "training", True),
                                  (last.head[2], "forward", lambda x: x)):
            with patch.object(layer, key, value), self.assertRaises(ValueError):
                t.qualify(self.models, __file__)
        with last.head[0].register_forward_hook(lambda m, a, b: b), self.assertRaises(ValueError):
            t.typed(self.models)
        self.load.assert_not_called()

        def broken(weights, x):
            out = self.bias_only(weights, x)
            if out.length == 95:
                out.logits[2][7] += .01
            return out

        self.call.side_effect = broken
        with self.assertRaisesRegex(ValueError, "score error"):
            t.qualify(self.models, __file__)

    def test_malformed_features_never_reach_the_call(self):
        rust = self.t.qualify(self.models, __file__)
        typed = self.t.typed(self.models)
        self.call.reset_mock()
        row = [0.]*6
        for method in (rust, typed):
            for ids, flags in (([], []), ([1]*97, [row]*97), ([1], []), ([1], [[0.]*5]),
                               ([0], [row]), ([4], [row]), ([True], [row]), ([1], [None]),
                               ([1], [[float("nan")]*6]), ([1], [[.5]*6]), ([1], [[True]*6])):
                with self.assertRaises(ValueError):
                    method(ids, flags)
        self.assertEqual((rust.calls, rust.fallbacks), (0, 0))
        self.call.assert_not_called()

    def test_panel_retry_uses_snapshot_even_when_late_output_fails(self):
        t = self.t
        rust = t.qualify(self.models, __file__)
        with t.torch.no_grad():
            for model in self.models:
                model.head[2].bias.zero_()
                model.vocab.clear()
        self.assertEqual(rust(self.data), self.expected)
        self.call.side_effect = None
        for i, fault in enumerate(("status", "length", "type", "os", float("nan"), 1e17,
                                   float("inf"), 0., 1e-4, 2e-4), 1):
            out = self.bias_only(*self.call.call_args.args)
            out.logits[0][0] = 9.  # A plausible error in an earlier row must also be discarded.
            if fault == "status":
                out.status = 1
            elif fault == "length":
                out.length += 1
            elif fault == "type":
                out = None
            elif fault == "os":
                self.call.side_effect = OSError
            else:
                out.logits[2][0] = fault
            self.call.return_value = out
            self.assertEqual(rust(*self.data), self.expected)
            self.assertEqual((rust.calls, rust.fallbacks), (i+1, i))
            self.call.side_effect = None

    def test_mean_softmax_can_tie_when_no_individual_ties(self):
        rust = self.t.qualify(self.models, __file__)
        self.call.side_effect = None
        for fault in ("gate", "program", "single_program"):
            out = self.bias_only(rust._weights, self.t._input(*self.data))
            if fault == "gate":
                for row, p in zip(out.logits, (.8, .4, .3)):
                    row[:2] = [0., log(p/(1-p))]
            elif fault == "program":
                out.logits[0][2] = out.logits[1][3] = 10.
                out.logits[2][4] = 1.
            else:
                out.logits[2][7] = out.logits[2][4]
            self.call.return_value = out
            self.assertEqual(rust(*self.data), self.expected)
        self.assertEqual((rust.calls, rust.fallbacks), (3, 3))

    def test_all_retried_does_not_pass_as_native(self):
        t = self.t
        with t.torch.no_grad():
            self.models[1].head[2].bias.zero_()
        with patch.object(t.torch, "get_num_threads", return_value=1), \
                self.assertRaisesRegex(ValueError, "Missing native calls"):
            t.measure(self.models, __file__, [self.data])
