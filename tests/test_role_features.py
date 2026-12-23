"""Role feature controls with synthetic weights and no external data or library."""
import ctypes as c
from dataclasses import replace
from importlib.util import find_spec
import json
from pathlib import Path
import unittest
from unittest.mock import patch


class ReportTests(unittest.TestCase):
    def test_whole_proposals_and_active_links_including_refusals(self):
        folder = Path(__file__).resolve().parents[1]/"experiments/results"
        report = json.loads((folder/"role_features.json").read_bytes())
        prior = json.loads((folder/"paired_arithmetic.json").read_bytes())
        for key in ("manifest", "seeds"):
            self.assertEqual(report[key], prior[key])
        self.assertEqual(report["threads"], 1)
        roster = dict(SVAMP=(1000, 1000, 995, 949), opening=(24, 24, 17, 17),
                      question=(24, 0, 0, 0), joined=(24, 24, 24, 23))
        self.assertEqual(set(report["coverage"]), set(roster))
        for group, row in report["coverage"].items():
            self.assertEqual(tuple(row[k] for k in ("texts", "eligible", "linked", "proposals")), roster[group])
            self.assertEqual((row["mismatches"], row["retries"]), (0, 0))
        self.assertEqual(len(report["warm_rounds"]), 3)
        for trial in report["warm_rounds"]:
            for key in ("whole", "encoding"):
                self.assertEqual(set(trial[key]), {"original", "shared", "typed", "native"})
                for timing in trial[key].values():
                    self.assertGreaterEqual(timing["p95_us"], timing["median_us"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class RoleFeaturesTests(unittest.TestCase):
    def setUp(self):
        from experiments import role_features as f
        self.f = f
        models = []
        with f.torch.random.fork_rng(devices=[]), f.torch.no_grad():
            for seed in f.roles.SEEDS:
                m = f.roles.Reader({f.roles.NUM: 2}, "linked", seed).eval().requires_grad_(False)
                for p in m.parameters():
                    p.zero_()
                m.head.bias[0] = 5.
                models.append(m)
        self.panel = f.arithmetic._Panel("words", tuple(models), True)
        library = self.enterContext(patch.object(c, "CDLL")).return_value
        self.call = library.corollary_role_features_v1
        self.call.side_effect = self.reference
        self.raw = "2 Ása 3 Zoë. Zoë Ása?"

    def reference(self, labels, n, start):
        f = self.f
        if labels is None or labels[:n].count(0) > f.SLOTS:
            return f.Features(status=1)
        # Reconstruct lexical equality from addresses alone.
        words = tuple(str(i) if i else f.roles.NUM for i in labels[:n])
        text = f.roles.base.parse("1 2")
        _, rows, _, edges = f.roles.encode((replace(text, words=words), start), {}, "linked")
        result = f.Features(length=n)
        result.body[:] = [v for row in rows+edges for v in row]
        return result

    def test_refuse_wrong_modes_fit_order_or_vocabulary(self):
        f, p = self.f, self.panel
        for panel in (replace(p, mode="masked"), replace(p, models=p.models[::-1]),
                      replace(p, models=p.models[:2])):
            with self.assertRaises(ValueError):
                f.share(panel)
        for key, value in (("arm", "context"), ("vocab", {}), ("training", True)):
            with patch.object(p.models[1], key, value), self.assertRaises(ValueError):
                f.share(p)

    def test_qualification_detects_in_range_feature_drift(self):
        def drift(labels, n, start):
            out = self.reference(labels, n, start)
            if n == 128:
                out.body[0] = 0.5
            return out
        self.call.side_effect = drift
        with self.assertRaisesRegex(ValueError, "Changed role tensors"):
            self.f.qualify(self.panel, __file__)

    def test_explicit_dtypes_preserve_every_tensor_without_inference(self):
        f = self.f
        sample = f.roles.base.prepare(self.raw)
        expected = f.share(self.panel).tensors(sample)
        with patch.object(f.roles, "tensors", side_effect=AssertionError("inferred dtypes")):
            explicit = f.share(self.panel, explicit=True)
            f._check(explicit.tensors(sample), expected)
            self.assertEqual(explicit(self.raw).value, 5)
            self.assertEqual(explicit.fallbacks, 0)

    def test_one_encoding_unknown_spelling_signed_and_quorum(self):
        f = self.f
        self.assertEqual(c.sizeof(f.Features), 11272)
        panel = replace(self.panel, mode="signed")
        fast = f.qualify(panel, __file__)
        self.call.reset_mock()
        self.assertIsNone(fast("Only 1"))
        self.assertEqual(fast(self.raw), panel(self.raw))
        self.call.assert_called_once()
        self.assertEqual(self.call.call_args.args[0][:6], [0, 2, 0, 4, 4, 2])
        self.assertEqual(fast.infer(self.raw), (5, (0, 0, 1)))
        self.assertEqual((fast.calls, fast.fallbacks, fast.quorum), (2, 0, True))
        shared = f.share(panel)
        with patch.object(f.roles, "tensors", wraps=f.roles.tensors) as encode:
            self.assertEqual(shared(self.raw).value, 5)
            encode.assert_called_once()

    def test_atomic_reference_retry_on_invalid_native_response(self):
        f = self.f
        fast = f.qualify(self.panel, __file__)
        expected = self.panel(self.raw)
        self.assertIsNotNone(expected)
        for m in self.panel.models:
            m.head.bias.zero_()
            m.vocab.clear()
        self.assertIsNone(self.panel(self.raw))
        self.call.side_effect = None
        out = self.reference(f.Labels(0, 2, 0, 4, 4, 2), 6, 4)
        for i, (index, value) in enumerate(((0, -1), (0, float("nan")), (0, 2), (6*f.F, 1),
                                             (f.WIDTH*f.F+6, 1), (f.WIDTH*(f.F+2), 1)), 1):
            bad = f.Features.from_buffer_copy(out)
            bad.body[index] = value
            self.call.return_value = bad
            self.assertEqual(fast(self.raw), expected)
            self.assertEqual(fast.fallbacks, i)
        for bad in (None, f.Features(status=1, length=6), f.Features(length=5)):
            self.call.return_value = bad
            self.assertEqual(fast(self.raw), expected)
        self.call.side_effect = OSError
        self.assertEqual(fast(self.raw), expected)
        self.assertEqual((fast.calls, fast.fallbacks), (10, 10))
