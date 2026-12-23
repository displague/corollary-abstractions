"""Fail-closed role scoring without local credentials, checkpoints or a DLL."""
import ctypes as c
from importlib.util import find_spec
import unittest
from unittest.mock import patch


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class RoleNativeTests(unittest.TestCase):
    def setUp(self):
        from experiments import role_native as r
        self.r = r
        models = []
        vocab = {r.roles.NUM: 2, "a": 3, "b": 4}
        with r.torch.random.fork_rng(devices=[]):
            for seed in r.roles.SEEDS:
                r.torch.random.default_generator.manual_seed(seed)
                model = r.roles.Reader(vocab, "linked", seed)
                models.append(model.eval().requires_grad_(False))
        self.panel = r.kernel.specialize(r.kernel.arithmetic._Panel("words", tuple(models)))
        self.models = models
        self.load = self.enterContext(patch.object(c, "CDLL"))
        self.call = self.load.return_value.corollary_role_v1
        self.call.side_effect = self.original
        self.sample = r.roles.base.prepare("2 a 4 b 6 a. b a?")
        self.x = self.panel.encoder.tensors(self.sample)

    def original(self, weights, x, out):
        # Reconstruct only from the ABI input. Run the original, unspecialized
        # readers, including both masks and their own query boundary.
        if weights is None or x is None or not x.length or out is None:
            return 1
        t = self.r.torch
        ids = t.frombuffer(x.ids, dtype=t.long).view(1, 128)
        rows = t.frombuffer(x.features, dtype=t.float32).view(1, 128, 12)
        pos = t.frombuffer(x.positions, dtype=t.long).view(1, 10)
        edges = t.frombuffer(x.edges, dtype=t.float32).view(1, 10, 128)
        scores = t.cat([m(ids, rows, pos, edges) for m in self.models])
        t.frombuffer(out, dtype=t.float32).view_as(scores).copy_(scores)
        return 0

    def test_packing_mask_order_and_supplied_edges(self):
        r = self.r
        self.assertEqual((c.sizeof(r.Panel), c.sizeof(r.Input), c.sizeof(r.Scores)),
                         (445128, 12384, 4812))
        native = r.qualify(self.panel, __file__)
        self.assertEqual(native.qualification_errors, (0., 0., 0.))
        probes = [args.args[1] for args in self.call.call_args_list[2:]]
        self.assertEqual({x.count for x in probes}, set(range(2, 11)))
        self.assertEqual(max(x.length for x in probes), 128)
        for packed, m in zip(native._weights, self.models, strict=True):
            self.assertEqual(packed.rows, 5)
            self.assertEqual(packed.embedding[:80], m.embedding.weight.flatten().tolist())
            expected = []
            for layer in (m.local, m.context, m.anchor, m.request, m.left, m.right,
                          m.order, m.head, m.missing):
                expected.extend(layer.weight.movedim(0, -1).flatten().tolist())
                expected.extend(layer.bias.tolist())
            self.assertEqual(packed.body[:], expected)
        expected = self.panel._scores(self.sample, self.x)
        # No retokenization or recomputing links. Change only the prepared edges.
        with patch.object(r.roles, "bridge", side_effect=AssertionError("recomputed")):
            got = native(self.sample, self.x)
            self.assertTrue(r.torch.equal(got, expected))
            ablated = (*self.x[:3], r.torch.zeros_like(self.x[3]))
            altered = native(self.sample, ablated)
            self.assertFalse(r.torch.equal(altered, got))
            self.assertTrue(r.torch.equal(altered, self.panel._scores(self.sample, ablated)))
            self.assertTrue(r.torch.equal(got, expected))  # Second call did not alias the first.
        self.assertEqual((native.calls, native.fallbacks), (2, 0))

    def test_changed_reader_never_reaches_the_library(self):
        r, panel = self.r, self.panel
        last = panel.models[-1]
        for obj, name, bad in ((last, "vocab", {}), (last, "arm", "context"),
                               (last.local, "padding", (1,)), (last.context, "dilation", (1,)),
                               (last.head, "forward", lambda x: x), (last.missing, "training", True)):
            with patch.object(obj, name, bad), self.assertRaises(ValueError):
                r.qualify(panel, __file__)
        with last.context.register_forward_hook(lambda *args: None), self.assertRaises(ValueError):
            r.qualify(panel, __file__)
        with r.torch.inference_mode():
            last.embedding.weight[0, 0] = float("nan")
        with self.assertRaises(ValueError):
            r.qualify(panel, __file__)
        self.load.assert_not_called()

    def test_qualification_rejects_late_finite_drift(self):
        def altered(weights, x, out):
            status = self.original(weights, x, out)
            if status == 0 and x.length == 128:
                out[2][400] += .001
            return status

        self.call.side_effect = altered
        with self.assertRaisesRegex(ValueError, "score error"):
            self.r.qualify(self.panel, __file__)
        self.call.side_effect = lambda *args: 0
        with self.assertRaisesRegex(ValueError, "accepted invalid buffers"):
            self.r.qualify(self.panel, __file__)

    def test_discard_entire_failed_result_and_recover_snapshot(self):
        r = self.r
        native = r.qualify(self.panel, __file__)
        expected = self.panel._scores(self.sample, self.x)
        with r.torch.inference_mode():
            self.panel.models[0].head.bias.add_(123.)
        self.assertFalse(r.torch.equal(self.panel._scores(self.sample, self.x), expected))
        self.assertTrue(r.torch.equal(native.reference(self.sample, self.x), expected))
        for i, fault in enumerate(("status", "no output", "os", "invalid mask", 1e27,
                                   float("nan"), float("inf"), -float("inf")), 1):
            def corrupted(weights, x, out):
                if fault == "os":
                    raise OSError
                if fault == "no output":
                    return 0
                self.original(weights, x, out)
                out[0][1] += 100.  # Discard this row even when the third one fails.
                if fault == "status":
                    return 1
                if fault == "invalid mask":
                    out[2][0] = 0.
                else:
                    out[2][400] = fault
                return 0

            self.call.side_effect = corrupted
            self.assertTrue(r.torch.equal(native(self.sample, self.x), expected))
            self.assertEqual((native.calls, native.fallbacks), (i, i))

    def test_invalid_tensor_metadata_never_crosses_the_boundary(self):
        r = self.r
        native = r.qualify(self.panel, __file__)
        self.call.reset_mock()
        ids, rows, pos, edges = self.x
        for x in ((ids.int(), rows, pos, edges), (ids, rows[:, :-1], pos, edges),
                  (ids, rows, pos), (ids, rows, pos, edges.double())):
            with self.assertRaises(ValueError):
                native._raw(self.sample, x)
        with r.torch.autocast("cpu"), self.assertRaises(ValueError):
            native(self.sample, self.x)
        self.assertEqual(native.fallbacks, 1)
        self.call.assert_not_called()
