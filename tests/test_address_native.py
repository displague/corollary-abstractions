"""Check the address bridge with synthetic data and a stub C function only."""

from array import array
import ctypes as c
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class AddressNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1] / "experiments"
        with patch.object(sys, "path", [str(root), *sys.path]):
            import address_native as n
        cls.n = n
        cls.sample = n.reader.prepare("Mivo has 2 coins. Lani has 5 coins. Compare Lani with Mivo.")
        cls.vocab = {n.reader.NUM: 2, "coins": 3}

    def test_layout_and_literal_positions(self):
        n = self.n
        self.assertEqual([c.sizeof(t) for t in (n.Weights, n.Turn, n.Scores)], [74736, 5752, 1604])
        self.assertEqual([getattr(n.Turn, k).offset for k, _ in n.Turn._fields_],
                         [0, 512, 5632, 5672])
        self.assertEqual(n.Scores.scores.offset, 4)
        encoded = n.reader.encode_one(self.sample, self.vocab, "query")
        turn = n.Turn.make(encoded)
        self.assertEqual(turn.ids[:8], [1, 1, 2, 3, 1, 1, 2, 3])
        self.assertEqual(turn.pos[:4], [2, 6, -1, -1])
        self.assertEqual(turn.links[:6], [2, 4, 2, 4, 0, 0])
        self.assertEqual(turn.features[8:10], [0., 1.])
        self.assertEqual(turn.features[48:50], [1., 0.])
        self.assertEqual(turn.features[:], list(array("f", (x for row in encoded[1] for x in row))))

    def test_reject_shapes_and_wrapped_integers(self):
        n = self.n
        encoded = n.reader.encode_one(self.sample, self.vocab, "query")
        for index, invalid in ((0, [1]), (1, [(0.,)*9]*128), (2, [-1]*9),
                               (3, [(0,)]*10), (0, [2**32 + 1]*128), (0, [True]*128),
                               (2, [2**32 - 1]*10), (3, [(-1, 2)]*10)):
            changed = list(encoded)
            changed[index] = invalid
            with self.subTest(index=index), self.assertRaises(ValueError):
                n.Turn.make(changed)
        encoded[1][-1] = (1.,)*10
        with self.assertRaisesRegex(ValueError, "padding"):
            n.Turn.make(encoded)

    def test_changed_manifest_is_rejected_before_loading(self):
        n = self.n
        home = Path(self.enterContext(TemporaryDirectory()))
        path = home / "report.json"
        path.write_text("{}", encoding="utf8")
        with patch.object(n.reader, "load_all") as read, patch.object(n.c, "CDLL") as dll:
            with self.assertRaisesRegex(ValueError, "manifest"):
                n.load_all(home, path)
            read.assert_not_called()
            dll.assert_not_called()

    def test_pin_binds_fit_vocabulary_weights_and_order(self):
        n = self.n
        with n.torch.random.fork_rng(devices=[]):
            vocab = {n.reader.NUM: 2, **{f"token{i}": i for i in range(3, 231)}}
            model = n.reader.Reader(vocab, "query", 11).eval()
        raw = b"".join(array("f", p.detach().flatten().tolist()).tobytes() for p in model.parameters())
        pin = sha256(json.dumps(vocab, sort_keys=True).encode() + raw).hexdigest()
        with patch.object(n, "PINS", {"query-11": pin}):
            self.assertEqual(bytes(n.parameters(model)), raw)
            for field, value in (("seed", 23), ("arm", "zero"), ("training", True),
                                 ("vocab", {**vocab, "token3": 4})):
                with patch.object(model, field, value), self.assertRaises(ValueError):
                    n.parameters(model)
            with n.torch.no_grad():
                model.head.bias.add_(1)
            with self.assertRaises(ValueError):
                n.parameters(model)

    def result(self):
        # Exactly six legal programs for two numbers. The highest logit is
        # subtraction yielding -3. The count constraint should pick addition.
        scores = self.n.Scores()
        scores.scores[:] = [float("-inf")]*400
        for index, value in ((101, 6), (1, 5), (201, 4), (110, 3), (301, 2), (310, 1)):
            scores.scores[index] = value
        return scores

    def native(self, result):
        n = self.n
        ref = Mock(vocab=self.vocab, arm="query", seed=11)
        ref.scores.return_value = n.torch.tensor(self.result().scores[:]).reshape(1, 4, 10, 10)
        return n._Native(ref, n.Weights(), Mock(return_value=result))

    def test_compare_counts_legal_and_masked_then_uses_the_native_output(self):
        n = self.n
        model = self.native(self.result())
        checks = n.compare(model, [self.sample])
        self.assertEqual((checks["finite"], checks["masked"], checks["max_error"]), (6, 394, 0))
        self.assertEqual(model.calls, 0)
        model.reference.scores.reset_mock()
        self.assertEqual(model.predict(self.sample), (1, 0, 1))
        self.assertEqual(n.decode([self.sample], model.scores([self.sample])),
                         ([(1, 0, 1)], [(0, 0, 1)]))
        self.assertEqual((model.calls, model.fallbacks), (2, 0))
        model.reference.scores.assert_not_called()

    def test_protect_count_tie_even_with_a_clear_raw_winner(self):
        n = self.n
        result = self.result()
        result.scores[201] = 5 + n.TOLERANCE/3
        model = self.native(result)
        model.reference.scores.return_value[0, 2, 0, 1] = 5 - n.TOLERANCE/3
        checks = n.compare(model, [self.sample])
        self.assertEqual(checks["near_ties"], 1)
        self.assertEqual(checks["raw_mismatches"], 0)
        self.assertEqual(checks["count_mismatches"], 1)
        self.assertEqual(checks["guarded_count_mismatches"], 0)
        self.assertEqual(n.decode([self.sample], model.scores([self.sample]))[1], [(0, 0, 1)])
        self.assertEqual((model.calls, model.fallbacks), (1, 1))

    def test_torch_only_guard_and_buffer_ownership(self):
        n = self.n
        for value in (4., 5., 5. + n.TOLERANCE, 5. + 3*n.TOLERANCE):
            result = self.result()
            result.scores[201] = value
            a, near = n._checked(result, 2)
            with patch.object(n, "np", None):
                b, other = n._checked(result, 2)
                result.scores[201] = float("inf")
                with self.assertRaises(ValueError):
                    n._checked(result, 2)
            self.assertEqual(near, other)
            self.assertTrue(a.isfinite()[2, 0, 1])
            self.assertTrue(n.torch.equal(a, b))

    def test_bad_masks_or_scores_fail_qualification_and_trigger_runtime_fallback(self):
        n = self.n
        for index, value in ((0, 1.), (0, float("nan")), (1, float("-inf")),
                             (1, float("inf")), (1, float("nan")), (None, 1)):
            result = self.result()
            if index is None:
                result.status = value
            else:
                result.scores[index] = value
            model = self.native(result)
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                n.compare(model, [self.sample])
            self.assertEqual(model.predict(self.sample), (1, 0, 1))
            self.assertEqual((model.calls, model.fallbacks), (1, 1))

    def test_nonwinning_drift_fails_even_if_both_decisions_match(self):
        result = self.result()
        result.scores[310] += .001
        with self.assertRaisesRegex(ValueError, "tolerance"):
            self.n.compare(self.native(result), [self.sample])
        with self.assertRaisesRegex(ValueError, "Empty"):
            self.n.compare(self.native(result), [])

    def test_synthetic_qualification_covers_slot_range_and_boundary(self):
        samples = self.n.probes()
        self.assertEqual({len(t.values) for t, _ in samples}, set(range(2, 11)))
        self.assertEqual(max(len(t.words) for t, _ in samples), 128)
        self.assertTrue(any(start == 0 for _, start in samples))


if __name__ == "__main__":
    unittest.main()
