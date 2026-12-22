"""Offline controls for the optional choice scorer. Approval is always temporary."""
import ctypes as c
from hashlib import sha256
from importlib.util import find_spec
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class ResultTests(unittest.TestCase):
    def test_saved_result_counts_every_reader_and_both_controls(self):
        folder = ROOT/"experiments"/"results"
        report = json.loads((folder/"choice_native_cost.json").read_bytes())
        training = (folder/"choice_training.json").read_text(encoding="utf8")
        self.assertEqual(report["provenance"]["manifest"], sha256(training.encode()).hexdigest())
        self.assertNotIn("checkout", report["provenance"])
        self.assertEqual(report["threads"], 1)
        self.assertEqual({k+".pt" for k in report["readers"]}, set(json.loads(training)["checkpoints"]))
        for reader in report["readers"].values():
            for group, inputs, calls in (("training", 120, 120), ("invented", 40, 36)):
                row = reader["checks"][group]
                self.assertEqual((row["inputs"], row["calls"]), (inputs, calls))
                self.assertLessEqual(max(row["max_intent_error"], row["max_pointer_error"]), 1e-4)
                self.assertTrue(0 < row["non_declines"] < inputs)
                for key in ("decision_mismatches", "raw_intent_mismatches", "raw_pointer_mismatches"):
                    self.assertEqual(row[key], 0)
        for key in ("python", "rust"):
            total = sum(v["training_ms"][key]["n"] for v in report["readers"].values())
            self.assertEqual(report["training_ms"][key]["n"], total)
            self.assertEqual(total, 6 * 120 * report["rounds"])


@unittest.skipUnless(find_spec("torch"), "Optional Torch reader")
class ChoiceNativeTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        from experiments.owner_choice import learn, native, native_cost
        self.learn, self.native, self.cost = learn, native, native_cost
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.stamp = folder/"choice.json"
        self.enterContext(patch.object(native, "stamp", return_value=self.stamp))

    def test_layout_and_explicit_approval(self):
        p = self.native
        self.assertEqual([c.sizeof(t) for t in (p.Weights, p.Sentence, p.Scores)], [38180, 96, 536])
        self.assertIs(p.predict, self.learn.predict)
        with patch.object(p, "_Native") as bind, patch.object(p, "receipt", return_value=b"now"):
            with self.assertRaises(RuntimeError):
                p.load("words", 11)
            self.stamp.write_bytes(b"old")
            with self.assertRaises(RuntimeError):
                p.load("words", 11)
            bind.assert_not_called()
            self.stamp.write_bytes(b"now")
            self.assertIs(p.load("words", 11), bind.return_value)
            bind.assert_called_once_with("words", 11)

    def test_sources_must_stay_fixed_during_qualification(self):
        p = self.native
        self.stamp.write_bytes(b"then")
        with patch.object(p, "receipt", side_effect=[b"then", b"now"]), patch.object(p, "_Native"), \
                patch.object(self.cost, "samples"), patch.object(self.cost, "compare"):
            with self.assertRaisesRegex(ValueError, "changed"):
                p.qualify()
        self.assertFalse(self.stamp.exists())

    def test_checkpoint_checked_before_loading_or_binding(self):
        p = self.native
        manifest = p.manifest()
        self.assertEqual(set(p.PINS), {(a, s) for a in self.learn.ARMS for s in self.learn.SEEDS})
        self.assertEqual({f"{a}-{s}.pt" for a, s in p.PINS}, set(manifest["checkpoints"]))
        directory = self.stamp.parent
        (directory/"words-11.pt").write_bytes(b"bad")
        with patch.object(self.learn, "DIRECTORY", directory), patch.object(self.learn, "load") as read, \
                patch.object(p, "manifest", return_value=manifest), patch.object(c, "CDLL") as dll:
            for pair in (("bad", 11), ("words", 42), ("words", 11)):
                with self.assertRaises(ValueError):
                    p._Native(*pair)
            read.assert_not_called()
            dll.assert_not_called()

    def test_parameters_pin_includes_vocabulary_arm_seed_and_weights(self):
        p, learn = self.native, self.learn
        with p.torch.random.fork_rng(devices=[]):
            p.torch.random.default_generator.manual_seed(13673)
            m = learn.Reader({f"x{i}": i+4 for i in range(154)}, "words").eval().requires_grad_(False)
        raw = b"".join(v.numpy().tobytes() for v in m.parameters())
        pin = sha256(json.dumps(m.vocab, sort_keys=True).encode()+raw).hexdigest()
        with patch.dict(p.PINS, {("words", 11): pin}):
            self.assertIsInstance(p._parameters(m, "words", 11), p.Weights)
            for pair in (("shape", 11), ("words", 23)):
                with self.assertRaises(ValueError):
                    p._parameters(m, *pair)
            with patch.dict(m.vocab, {"extra": 1}), self.assertRaises(ValueError):
                p._parameters(m, "words", 11)
            m.pointer.bias.add_(1)
            with self.assertRaises(ValueError):
                p._parameters(m, "words", 11)

    def fake(self):
        p = self.native
        m = object.__new__(p._Native)
        m.arm, m.vocab = "words", {}
        m.calls = m.fallbacks = 0
        m.weights = p.Weights()
        s = p.Scores()
        s.intents[3] = 1.
        s.pointers[0][:] = [0., 1., 1., 1.]
        s.pointers[1][0] = 1.
        for row in s.pointers[2:]:
            row[:] = [-1e4]*4
        m.call = Mock(return_value=s)
        m.reference = Mock()
        return m

    def test_decoder_edges_and_native_inputs(self):
        p = self.native
        m = self.fake()
        for line in ("", "_  ", "zop " * 32):
            self.assertEqual(p.predict(m, line), self.learn.DECLINE)
        m.call.assert_not_called()
        self.assertEqual(p.predict(m, "Vûna"), ("reply", "vûna", None, None, None))
        self.assertEqual(p.predict(m, "7"), self.learn.DECLINE)
        m.reference.assert_not_called()
        self.assertEqual((m.calls, m.fallbacks), (2, 0))
        x = self.learn.encode(["zop"], {}, "words")
        ids, flags = (p.torch.tensor([v]) for v in x)
        for bad in (ids[:, :-1], ids.float(), ids+256, ids-256):
            with self.assertRaises(ValueError):
                m.logits(bad, flags)
        self.assertEqual(m.call.call_count, 2)

    def test_bad_status_mask_nonfinite_and_close_calls_retry_reference(self):
        p = self.native
        x = self.learn.encode(["zop"], {}, "words")
        ids, flags = (p.torch.tensor([v]) for v in x)
        for key, value in (("status", 1), ("intent", 1-p.TOLERANCE), ("pointer", 1-p.TOLERANCE),
                           ("intent", float("nan")), ("pointer", float("inf")),
                           ("intent", 1e20), ("pointer", -1e4), ("padding", 0.)):
            with self.subTest(key=key, value=value):
                m = self.fake()
                s = m.call.return_value
                if key == "status":
                    s.status = value
                elif key == "intent":
                    s.intents[2] = value
                elif key == "pointer":
                    s.pointers[0][0] = value
                else:
                    s.pointers[2][3] = value
                self.assertIs(m(ids, flags), m.reference.return_value)
                m.reference.assert_called_once_with(ids, flags)
                self.assertEqual((m.calls, m.fallbacks), (1, 1))

    @unittest.skipUnless(os.environ.get("COROLLARY_TEST_CHOICE_BUILD") == "1",
                         "Set COROLLARY_TEST_CHOICE_BUILD=1 for a trusted local release build")
    def test_real_build_six_frozen_models_and_local_qualification(self):
        p = self.native
        self.addCleanup(p.torch.set_num_threads, p.torch.get_num_threads())
        p.torch.set_num_threads(1)
        checks = p.qualify()
        self.assertEqual(self.stamp.read_bytes(), p.receipt())
        for arm, seed in p.PINS:
            model = p.load(arm, seed)
            self.assertEqual(p.predict(model, "Vûna"), self.learn.predict(model.reference, "Vûna"))
            for group, inputs, calls in (("training", 120, 120), ("invented", 40, 36)):
                row = checks[f"{arm}-{seed}"][group]
                self.assertEqual((row["inputs"], row["calls"]), (inputs, calls))
                self.assertLess(row["retries"], calls)
                self.assertLessEqual(max(row["max_intent_error"], row["max_pointer_error"]), p.TOLERANCE)
                self.assertEqual(row["decision_mismatches"], 0)
        self.stamp.unlink()
        with self.assertRaises(RuntimeError):
            p.load("words", 11)
