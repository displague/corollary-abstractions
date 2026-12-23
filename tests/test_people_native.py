"""ADR 0149. Exercise the larger binding with fresh, untrained CPU readers."""
import ctypes as c
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1] / "experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class PeopleNativeTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        import people_native as native
        import torch

        self.native, self.torch = native, torch
        self.build = native.prior.quantity_native
        self.addCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.random.default_generator.manual_seed(149)
        tokens = ("<num>", "<source>", "<output>", "x", *native.fit.SLOTS)
        self.vocab = {word: i for i, word in enumerate(tokens, 2)}
        self.models = tuple(native.fit.Reader(dict(self.vocab)).eval().requires_grad_(False)
                            for _ in range(3))
        self.panel = native.chat.Panel("ordered", self.models)

    def guarded(self):
        q = self.build
        if not (q.BINARY.is_file() and q.stamp().is_file() and q.stamp().read_bytes() == q.receipt()):
            self.skipTest("Requires a qualified local quantity build")
        return self.native.Guarded(self.panel, q.BINARY)

    def test_layout_and_frozen_reader_contract(self):
        n = self.native
        self.assertEqual((c.sizeof(n.Scores), n.Scores.action.offset, n.Scores.roles.offset),
                         (1328, 4, 48))
        model = self.models[0]
        packed = n.Guarded.pack(model)
        self.assertEqual(packed.numel(), 21699 + 24 * (len(self.vocab) + 2))
        self.assertTrue(self.torch.equal(packed[-8:], model.roles.bias))
        old = n.prior.fit.Reader(self.vocab).eval().requires_grad_(False)
        with self.assertRaises(ValueError):
            n.Guarded.pack(old)
        for obj, field, value in ((model, "training", True), (model.far, "dilation", (1,)),
                                  (model, "vocab", {"x": 1}), (model.embed, "padding_idx", 1),
                                  (model, "roles", old.roles)):
            with self.subTest(field=field), patch.object(obj, field, value), self.assertRaises(ValueError):
                n.Guarded.pack(model)
        with model.local.register_forward_hook(lambda *_: None), self.assertRaises(ValueError):
            n.Guarded.pack(model)
        for param, bad in ((model.embed.weight[0], 1.), (model.action.bias, float("nan")),
                           (model.roles.bias, 65.)):
            saved = param.clone()
            param.fill_(bad)
            with self.assertRaises(ValueError):
                n.Guarded.pack(model)
            param.copy_(saved)

    def test_stale_build_and_wrong_panels_rejected_before_load(self):
        n, q = self.native, self.build
        with patch.object(c, "CDLL") as load, patch.object(q, "stamp") as stamp, \
                patch.object(q, "receipt", return_value=b"current"):
            stamp.return_value.read_bytes.return_value = b"stale"
            with self.assertRaisesRegex(ValueError, "Qualify"):
                n.Guarded(self.panel, q.BINARY)
            stamp.return_value.read_bytes.return_value = b"current"
            with self.assertRaisesRegex(ValueError, "Qualify"):
                n.Guarded(self.panel, __file__)
            for panel in (n.prior.chat.Panel("ordered", self.models),
                          n.chat.Panel("ordered", self.models[:2])):
                with self.assertRaises(ValueError):
                    n.Guarded(panel, q.BINARY)
            with patch.object(self.models[2], "vocab", {}), self.assertRaises(ValueError):
                n.Guarded(self.panel, q.BINARY)
            load.assert_not_called()

    def test_all_native_logits_match_including_last_slot_and_padding(self):
        engine = self.guarded()
        self.assertEqual(engine.qualification["calls"], 5)
        self.assertEqual((engine.calls, engine.failures, engine.retries), (0, 0, 0))
        self.assertEqual(engine.bytes, 3 * 4 * (21699 + 24 * (len(self.vocab) + 2)))
        self.assertEqual(engine._call.__name__, "corollary_people_v1")
        t = self.torch
        for seq in (("<name3>",), ("<num>", "unknown", "<name0>", "<name2>", "<num>"),
                    ("<name1>", "<num>", "<source>", "<name3>", "<num>") * 8):
            self.assertEqual(engine(seq), self.panel(seq))
            ids = self.native.fit.prior.encode(seq, self.vocab, "ordered")
            for model, weights in zip(self.models, engine._weights, strict=True):
                scores = engine._call(weights.data_ptr(), weights.numel(), (c.c_uint32 * 40)(*ids), 40)
                self.assertEqual(scores.status, 0)
                actions, roles = model(t.tensor([ids]))
                t.testing.assert_close(t.tensor(scores.action[:]), actions[0], rtol=0, atol=1e-4)
                t.testing.assert_close(t.tensor([row[:] for row in scores.roles]), roles[0],
                                       rtol=0, atol=1e-4)
        self.assertEqual(engine.failures, 0)
        self.assertLess(engine.retries, engine.calls)

    def test_audit_checks_every_score_even_when_action_is_tied(self):
        for model in self.models:
            model.action.weight.zero_()
            model.action.bias.zero_()
        engine = self.guarded()
        self.assertEqual(engine.qualification["retries"], 5)
        seq = ("<num>",)
        self.assertEqual(engine(seq), self.panel(seq))
        self.assertEqual(engine.retries, 1)
        call = engine._call

        def drift(ptr, count, ids, width):
            scores = call(ptr, count, ids, width)
            if ptr == engine._weights[-1].data_ptr():
                scores.roles[39][7] += .01
            return scores

        with patch.object(engine, "_call", drift), self.assertRaisesRegex(ValueError, "logit drift"):
            engine(seq)

    def test_ambiguous_or_failed_last_vote_discards_both_earlier_votes(self):
        n = self.native
        for model in self.models:
            model.action.bias[-1] = model.roles.bias[-1] = 20.
        engine = self.guarded()
        seq = ("<name3>", "<num>")
        expected = n.chat.Decision("ask_<name3>", ("<name3>",))
        self.assertEqual(engine(seq), expected)
        self.assertEqual((engine.retries, engine.failures), (0, 0))
        # Caller mutations must never change the fallback snapshot.
        for model in self.models:
            model.action.bias[0] = 40.
        self.assertNotEqual(self.panel(seq), expected)
        engine.audit = False
        other = n.Scores()
        other.action[0] = other.roles[1][0] = 1.
        for field in ("action", "role"):
            close = n.Scores.from_buffer_copy(other)
            row = close.action if field == "action" else close.roles[1]
            row[-1] = 1. - n.prior.TOLERANCE
            with patch.object(engine, "_call", side_effect=[other, other, close]):
                self.assertEqual(engine(seq), expected)
        for fault in (n.Scores(status=1), OSError(), c.ArgumentError()):
            with patch.object(engine, "_call", side_effect=[other, other, fault]):
                self.assertEqual(engine(seq), expected)
        self.assertEqual((engine.retries, engine.failures), (2, 3))

    def test_bad_inputs_and_buffer_sizes(self):
        engine = self.guarded()
        with patch.object(engine, "_call") as call:
            for seq in ((), ("x",) * 41):
                with self.assertRaises(ValueError):
                    engine(seq)
            with self.torch.autocast("cpu"), self.assertRaises(ValueError):
                engine(("x",))
            call.assert_not_called()
        w = engine._weights[0]
        ids = c.c_uint32 * 40
        old = self.native.prior.fit.Reader(self.vocab).eval().requires_grad_(False)
        prior = self.native.prior.Guarded.pack(old)
        self.assertNotEqual(engine._call(prior.data_ptr(), prior.numel(), ids(1), 40).status, 0)
        for values, count, width in ((ids(1), w.numel() - 1, 40), (ids(1), w.numel(), 39),
                                     (ids(1, 0, 1), w.numel(), 40),
                                     (ids(len(self.vocab) + 2), w.numel(), 40)):
            self.assertNotEqual(engine._call(w.data_ptr(), count, values, width).status, 0)
