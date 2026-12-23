"""No model files or installed DLL required. Exercise the batch boundary and guards."""
import ctypes as c
from importlib.util import find_spec
from math import log
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class BindingNative(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import binding_native
        cls.b = binding_native

    def setUp(self):
        t = self.b.single
        self.models = []
        with t.torch.random.fork_rng(devices=[]), t.torch.no_grad():
            for i in range(3):
                m = t.fit.Reader({"first": 2, "second": 3}).eval()
                for p in m.parameters():
                    p.zero_()
                # The largest token ID controls both heads in this planted test.
                m.lexical.weight[:, 0] = t.torch.arange(4)
                m.local.weight[0, 0, 2] = m.context.weight[0, 0, 2] = 1.
                m.head[0].weight[0, 0] = m.head[0].weight[0, 32] = 1.
                m.head[2].bias[0] = m.head[2].bias[2] = 2.5
                m.head[2].weight[1, 0] = m.head[2].weight[3, 0] = 1.
                m.head[2].bias[4] = i
                self.models.append(m)
        flags = [[0.]*6]*3
        self.rows = [([i, 1, 1], flags) for i in (1, 2, 3)]
        self.call = self.enterContext(patch.object(c, "CDLL")).return_value.corollary_binding_v1
        self.call.side_effect = self.fake

    def fake(self, weights, batch, out):
        if not batch or not batch.count:
            return 1
        n = batch.length
        for i in range(batch.count):
            out[i].length = n
            maximum = sum(max((v for j, v in enumerate(batch.ids[i][:n])
                               if batch.flags[6*j+2] == side), default=0) for side in (0, 1))
            for k in range(3):
                out[i].logits[k][:] = [2.5, maximum, 2.5, maximum, k, 0., 0., 0.]
        return 0

    def test_matches_unbatched_and_preserves_order(self):
        b = self.b
        typed, single = b.typed(self.models), b.single.typed(self.models)
        native = b.qualify(self.models, __file__)
        self.assertEqual(native.qualification_errors, (0., 0., 0.))
        self.assertEqual([c.args[1].count for c in self.call.call_args_list[2:]], [1, 2, 3, 6, 10, 15, 45])
        rows = self.rows[::-1]*15
        expected = [single(row) for row in rows]
        self.assertEqual(native(rows), expected)
        self.assertEqual(typed(rows), expected)
        self.assertEqual((native.calls, native.fallbacks, native.recomputed), (45, 0, 0))
        self.assertNotEqual(expected[0], expected[-1])
        batch = self.call.call_args.args[1]
        self.assertEqual(batch.ids[0][:], [3, 1, 1]+[0]*93)

    def test_invalid_batch_does_not_call_native_or_count_work(self):
        b = self.b
        native = b.qualify(self.models, __file__)
        self.call.reset_mock()
        ids, flags = self.rows[0]
        changed = [[1.]*6]*3
        for method in (native, b.typed(self.models)):
            for bad in ([], self.rows*16, tuple(self.rows), [None], [(ids, flags), (ids, changed)],
                        [*self.rows, (ids[:2], flags[:2])], [*self.rows, ([1, 4, 1], flags)],
                        [*self.rows, (ids, [[False]*6]*3)]):
                with self.assertRaises(ValueError):
                    method(bad)
        self.assertEqual((native.calls, native.fallbacks), (0, 0))
        self.call.assert_not_called()

    def test_late_invalid_qualification_probe(self):
        def drift(w, x, out):
            status = self.fake(w, x, out)
            if x and x.count == 45:
                out[44].logits[2][7] += .01
            return status

        self.call.side_effect = drift
        with self.assertRaisesRegex(ValueError, "score error"):
            self.b.qualify(self.models, __file__)

    def test_invalid_or_ambiguous_proposal_retries_only_that_row(self):
        b = self.b
        native = b.qualify(self.models, __file__)
        expected = b.typed(self.models)(self.rows)
        for m in self.models:
            m.vocab.clear()
        for i, fault in enumerate(("length", "mean", "program", "tie", "score"), 1):
            def mutate(w, x, out):
                self.fake(w, x, out)
                out[2].logits[0][5] = .25  # Valid neighbor is preserved.
                out[1].logits[0][5] = .25  # Fault in last voter discards the entire proposal.
                if fault == "length":
                    out[1].length = 0
                elif fault == "mean":
                    for row, p in zip(out[1].logits, (.8, .4, .3)):
                        row[:2] = [0., log(p/(1-p))]
                elif fault == "program":
                    out[1].logits[2][3] = 2.5
                elif fault == "tie":
                    out[1].logits[2][1] = 2.5001
                else:
                    out[1].logits[2][4] = float("nan")
                return 0

            self.call.side_effect = mutate
            got = native(self.rows)
            self.assertEqual(got[:2], expected[:2])
            self.assertEqual(got[2][0][5], .25)
            self.assertEqual((native.calls, native.fallbacks, native.recomputed), (3*i, i, 3*i))

    def test_failed_call_retries_all(self):
        b = self.b
        native = b.qualify(self.models, __file__)
        expected = b.typed(self.models)(self.rows)
        self.call.side_effect = [OSError(), 1]
        for _ in range(2):
            self.assertEqual(native(self.rows), expected)
        self.assertEqual((native.calls, native.fallbacks, native.recomputed), (6, 6, 6))

    def test_all_retries_cannot_claim_acceleration(self):
        b = self.b
        with b.torch.no_grad():
            for model in self.models:
                for p in model.parameters():
                    p.zero_()

        def tied(w, batch, out):
            if not batch or not batch.count:
                return 1
            for i in range(batch.count):
                out[i].length = batch.length
            return 0

        self.call.side_effect = tied
        single = b.single
        loop = single._Native(*single._prepare(self.models), lambda w, x: single.Scores(0, x.length))
        with patch.object(single, "qualify", return_value=loop), \
                patch.object(b.torch, "get_num_threads", return_value=1), \
                self.assertRaisesRegex(ValueError, "Missing native proposals"):
            b.measure(self.models, __file__, [self.rows])
