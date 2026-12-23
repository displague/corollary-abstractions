"""Synthetic scope ABI and guard checks. Never load weights or a native library."""

from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ScopeNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        from experiments.owner_replay import scope_native
        cls.s = scope_native
        cls.t = torch

    def test_probes_cover_all_valid_lengths_and_boundaries(self):
        lengths = {len(self.s.learn.tokenize(line)) for line in self.s.probes()}
        self.assertEqual(lengths, set(range(self.s.learn.WIDTH + 1)))

    def test_stale_approval_refused_before_loading(self):
        with TemporaryDirectory() as temp:
            stamp = Path(temp) / "stamp"
            with (patch.object(self.s.native, "stamp", return_value=stamp),
                  patch.object(self.s.native, "receipt", return_value=b"current"),
                  patch.object(self.s.scope_fit, "load") as loader,
                  patch.object(self.s.c, "CDLL") as library):
                with self.assertRaisesRegex(RuntimeError, "Missing"):
                    self.s.load_all()
                stamp.write_bytes(b"stale")
                with self.assertRaisesRegex(RuntimeError, "Stale"):
                    self.s.load_all()
                loader.assert_not_called()
                library.assert_not_called()

    def test_pin_uses_normalized_lf_including_final_newline(self):
        with TemporaryDirectory() as temp:
            stamp = Path(temp) / "stamp"
            stamp.write_bytes(b"current")
            path = Path(temp) / "manifest.json"
            with (patch.object(self.s.native, "stamp", return_value=stamp),
                  patch.object(self.s.native, "receipt", return_value=b"current"),
                  patch.object(self.s.scope_fit, "MANIFEST", path),
                  patch.object(self.s, "MANIFEST", sha256(b"{}\n").hexdigest())):
                path.write_bytes(b"{}\r\n")
                self.assertEqual(self.s._approval(), b"current")
                path.write_bytes(b"{}")
                with self.assertRaisesRegex(ValueError, "manifest"):
                    self.s._approval()

    def test_changed_stamp_before_opening_library(self):
        names = {k: Mock() for k in self.s.PINS}
        with (patch.object(self.s, "_approval", side_effect=[b"a", b"b"]),
              patch.object(self.s.scope_fit, "load", return_value=names),
              patch.object(self.s, "_weights"),
              patch.object(self.s.c, "CDLL") as library):
            with self.assertRaisesRegex(RuntimeError, "changed during loading"):
                self.s.load_all()
            library.assert_not_called()

    def test_parameter_layout_and_pin(self):
        s, torch = self.s, self.t
        vocab = {f"w{i}": i + 4 for i in range(154)}
        with torch.random.fork_rng(devices=[]):
            model = s.learn.Reader(vocab, "words").eval().requires_grad_(False)
        blob = bytes(torch.nn.utils.parameters_to_vector(model.parameters()).view(torch.uint8).tolist())
        pin = sha256(json.dumps(vocab, sort_keys=True).encode() + blob).hexdigest()
        with patch.dict(s.PINS, {"words-11": pin}):
            self.assertEqual(bytes(s._weights(model, "words-11")), blob)
            with self.assertRaisesRegex(ValueError, "seed"):
                s._weights(model, "words-23")
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                s._weights(model, "shape-11")
            model.vocab["different"] = 15
            with self.assertRaisesRegex(ValueError, "vocabulary"):
                s._weights(model, "words-11")
            model.vocab.pop("different")
            model.intent.bias[0] += .1
            with self.assertRaisesRegex(ValueError, "parameters"):
                s._weights(model, "words-11")
            with self.assertRaisesRegex(ValueError, "frozen"):
                s._weights(model.double(), "words-11")

    def _scope(self):
        torch = self.t

        def reference(ids, flags):
            pointers = torch.zeros((1, 32, 4))
            pointers[:, 0] = 2.
            pointers.masked_fill_(ids.eq(0).unsqueeze(-1), -1e4)
            return torch.tensor([[2., 0., 0., 0., 0.]]), pointers

        reference.vocab = {}
        reference.arm = "shape"
        model = self.s._Scope(reference, None, None)
        model.logits = reference
        return model

    def test_compare_uses_real_guard_and_deltas_not_lifetime_totals(self):
        m = self._scope()
        m.calls, m.fallbacks = 24, 7
        measures = self.s.compare(m, iter(["", "Yuu", "fly " * 32, "1 2", "h " * 31]))
        self.assertEqual((measures["inputs"], measures["skipped"], measures["calls"]), (5, 2, 3))
        self.assertEqual((measures["retries"], m.calls, m.fallbacks), (0, 27, 7))

    def test_guard_retries_a_pointer_flip_within_tolerance(self):
        m = self._scope()
        reference = m.reference

        def tied(ids, flags):
            scores, pointers = reference(ids, flags)
            pointers[0, 1, 3] = 2.
            return scores, pointers

        def drift(ids, flags):
            scores, pointers = tied(ids, flags)
            pointers[0, 1, 3] += .00005
            return scores, pointers

        m.reference, m.logits = tied, drift
        row = self.s.compare(m, ["Muar"])
        self.assertEqual(row["raw_pointer_mismatches"], 1)
        self.assertEqual(row["guarded_pointer_mismatches"], 0)
        self.assertEqual(row["retries"], 1)

    def test_hidden_nonwinner_drift_or_broken_mask_rejects_qualification(self):
        for mask in (False, True):
            m = self._scope()

            def corrupt(ids, flags):
                scores, pointers = m.reference(ids, flags)
                if mask:
                    pointers[0, -1, 1] = -99
                else:
                    scores[0, -1] += .001
                return scores, pointers

            m.logits = corrupt
            with self.assertRaisesRegex(ValueError, "drift"):
                self.s.compare(m, ["Muar"])
