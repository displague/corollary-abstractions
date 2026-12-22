"""Exercise the optional quantity bridge without activating a build or fetching assets."""

import ctypes as c
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "experiments"
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    from quantity_chat import Session
    from quantity_literals import parse


class OptionalReaderTests(unittest.TestCase):
    def test_reuse_keeps_approved_backend_and_discards_the_problem(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            from dialogue import Chat
            chat = Chat(profile="reuse")
            old = chat.problems
            old.models, old.native, old.status = [object()], object(), "loaded"
            old.problem, old.source = object(), "boxes"
            chat._clear()
            self.assertIs(chat.problems.native, old.native)
            self.assertIs(chat.problems.models, old.models)
            self.assertIsNone(chat.problems.problem)
            self.assertFalse(chat.problems.source)

    def test_retained_costs_cover_routed_calls_and_individual_votes(self):
        def evidence(name):
            return json.loads((ROOT / "results" / (name+".json")).read_bytes())
        report = evidence("quantity_cost")
        before = evidence("expression_default")
        outputs = {k: v["outputs_sha256"] for k, v in before["tasks"].items()}
        for run in report["routed"].values():
            self.assertEqual(run["public_outputs"], outputs)
            self.assertTrue(all(run["scripts"].values()))
        rust = report["routed"]["rust"]
        self.assertGreaterEqual(rust["calls"]-rust["fallbacks"], 900)
        self.assertLess(evidence("quantity_reset_loss")["routed"]["rust"]["calls"], 10)
        groups = report["benchmark"]["checks"]["groups"].values()
        self.assertEqual(sum(g["inputs"] for g in groups), 1120)
        self.assertTrue(all(g["max_error"] <= 1e-4 and not g["raw_mismatches"]
                            and not g["final_mismatches"] for g in groups))
        self.assertEqual(sum(g["controls"]["unseeded"]["mismatches"] for g in groups), 504)
        repeat = evidence("quantity_confirm")
        self.assertEqual(repeat["routed"]["rust"]["native_counts"]["SVAMP"], [990, 0])
        self.assertEqual(repeat["live_corrections"]["votes"], 318)
        self.assertEqual(repeat["live_corrections"]["turns"], 120)
        self.assertEqual(repeat["live_corrections"]["with_prior"], 16)

    def test_missing_reader_does_not_require_native_or_torch(self):
        with TemporaryDirectory() as tmp, patch.dict(sys.modules, {"quantity_reader": None,
                                                                  "quantity_native": None}):
            (Path(tmp) / "quantity-identity").mkdir()
            session = Session(Path(tmp))
            self.assertIsNone(session._models())
            self.assertIsNone(session.native)
            self.assertEqual(session.status, "unavailable")


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires PyTorch")
class QuantityNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import quantity_native
        cls.q = quantity_native

    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        self.text = parse("30 zims, 5 quids per 6 zims")
        self.prior = parse("20 zims, 5 quids per 6 zims")
        self.vocab = {"<num>": 2, "zims": 3, "quids": 4}

    def test_layout_and_feature_packing(self):
        q = self.q
        self.assertEqual([c.sizeof(t) for t in (q.Weights, q.Turn, q.Scores)],
                         [574956, 3744, 652])
        self.assertEqual([getattr(q.Turn, key).offset for key, _ in q.Turn._fields_],
                         [0, 512, 3072, 3112, 3392, 3672, 3712])
        self.assertEqual(q.Scores.scores.offset, 4)
        features = q.reader.features(self.text, self.prior, self.vocab)
        turn = q.Turn.make(features)
        self.assertEqual(turn.ids[:7], [2, 3, 2, 4, 1, 2, 3])
        self.assertEqual(turn.pos[:4], [0, 2, 5, -1])
        self.assertEqual(turn.mask[:4], [1, 1, 1, 0])
        self.assertEqual(turn.new[:], [v for row in features[3] for v in row])
        for index, bad in ((0, [2]), (1, features[1][:-1]), (2, [2**32] * 10),
                           (3, features[3] * 2), (5, [False]), (6, [])):
            with self.subTest(index=index), self.assertRaises(ValueError):
                changed = list(features)
                changed[index] = bad
                q.Turn.make(changed)

    def test_missing_optional_bridge_keeps_python_reader(self):
        home = Path(self.enterContext(TemporaryDirectory()))
        (home / "quantity-identity").mkdir()
        models = [Mock() for _ in range(3)]
        with patch.dict(sys.modules, {"quantity_native": None}), \
                patch.object(self.q.reader, "load", side_effect=models):
            session = Session(home)
            self.assertEqual(session._models(), models)
            self.assertIsNone(session.native)
            self.assertEqual(session.status, "loaded")

    def test_changed_weights_vocabulary_or_seed_order_rejected_before_loading(self):
        q = self.q
        torch = q.torch
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(11)
            vocab = {"<num>": 2, **{f"v{i}": i for i in range(3, 2329)}}
            models = [q.reader.Reader(dict(vocab)).eval() for _ in range(3)]
        raw = b"".join(p.detach().numpy().tobytes() for m in models for p in m.parameters())
        pin = sha256(json.dumps(vocab, sort_keys=True).encode() + raw).hexdigest()
        with patch.object(q, "PIN", pin), patch.object(q.c, "CDLL") as launch:
            self.assertEqual(bytes(q.parameters(models)), raw)
            for wrong in (models[:2], models[::-1]):
                with self.assertRaises(ValueError):
                    q.Native(wrong)
            models[0].train()
            with self.assertRaises(ValueError):
                q.Native(models)
            models[0].eval()
            for m in models:
                m.vocab["v3"] = 4
                with self.assertRaises(ValueError):
                    q.Native(models)
            for m in models:
                m.vocab["v3"] = 3
            with torch.no_grad():
                models[1].target.bias.add_(1)
            with self.assertRaises(ValueError):
                q.Native(models)
            launch.assert_not_called()

    def test_missing_stale_and_current_local_approval(self):
        q = self.q
        home = Path(self.enterContext(TemporaryDirectory()))
        library = home / "test-library"
        library.write_bytes(b"one")
        models = [Mock() for _ in range(3)]
        with patch.object(Path, "home", return_value=home), patch.object(q, "BINARY", library), \
                patch.object(q, "Native") as load:
            self.assertIsNone(q.select(models))
            q.stamp().parent.mkdir(parents=True)
            q.stamp().write_bytes(q.receipt())
            library.write_bytes(b"two")
            self.assertIsNone(q.select(models))
            library.write_bytes(b"one")
            with patch.object(q, "PIN", "changed"):
                self.assertIsNone(q.select(models))
            load.assert_not_called()
            self.assertIs(q.select(models), load.return_value)
            load.assert_called_once_with(models)
            load.side_effect = AttributeError("missing symbol")
            self.assertIsNone(q.select(models))

    def bridge(self):
        q = self.q
        models = [Mock(vocab=self.vocab) for _ in range(3)]
        for model in models:
            model.read.return_value = (q.reader.PASS, -1)
        with patch.object(q, "parameters", return_value=q.Weights()), \
                patch.object(q, "BINARY", Path(__file__)), patch.object(q.c, "CDLL"):
            native = q.Native(models)
        self.assertEqual(native.call.argtypes, [c.POINTER(q.Weights), c.POINTER(q.Turn)])
        self.assertIs(native.call.restype, q.Scores)
        result = q.Scores()
        for row in result.scores:
            row[:] = [-1e4] * 54
            row[:3] = [3, 1, 0]
            row[3:6] = [3, 2, 1]
            row[13:17] = [0, 1, 2, 3]
            row[24:27] = [1, 2, 3]
            row[34:37] = [3, 2, 1]
            row[44:47] = [1, 2, 3]
        native.call.return_value = result
        return native, result

    def test_single_uncertain_voter_replays_all_readers(self):
        native, result = self.bridge()
        self.assertEqual(native.consensus(self.text, self.prior), (("new", 0, 1, 2), 1))
        self.assertEqual(native.fallbacks, 0)
        # Action, second versus third factor, divisor, target, edit slot and value.
        for lower, upper in ((1, 0), (5, 4), (15, 16), (24, 25), (35, 34), (45, 46)):
            with self.subTest(index=lower):
                native, result = self.bridge()
                row = result.scores[2]
                if lower >= 34:
                    row[:3] = [1, 3, 0]
                row[lower] = row[upper] - self.q.TOLERANCE
                self.assertEqual(native.consensus(self.text, self.prior), (self.q.reader.PASS, -1))
                self.assertEqual((native.calls, native.fallbacks), (1, 1))
                for model in native.models:
                    model.read.assert_called_once_with(self.text, self.prior)

    def test_bad_native_output_falls_back(self):
        for index, value in ((0, float("nan")), (16, float("inf")), (7, 4), (34, -1e4),
                             (3, -1e5), (None, 1)):
            with self.subTest(index=index):
                native, result = self.bridge()
                if index is None:
                    result.status = value
                else:
                    result.scores[0][index] = value
                self.assertEqual(native.consensus(self.text, self.prior), (self.q.reader.PASS, -1))
                self.assertEqual(native.fallbacks, 1)

    def test_approved_local_build_matches_individual_readers(self):
        q = self.q
        paths = [q.reader.DIRECTORY / f"mixed-{s}.pt" for s in q.reader.SEEDS]
        if not q.BINARY.is_file() or not all(p.is_file() for p in paths):
            self.skipTest("optional native library and three checkpoints required")
        if not q.stamp().is_file() or q.stamp().read_bytes() != q.receipt():
            self.skipTest("local qualification required before loading native code")
        models = [q.reader.load(p) for p in paths]
        native = q.select(models)
        self.assertIsNotNone(native)
        with q.torch.inference_mode():
            for text, prior in ((self.prior, None), (self.text, self.prior),
                                (parse("Actually 12 quids"), self.text)):
                args = q.reader.batch([(text, prior)], models[0].vocab)
                for actual, model in zip(native.logits(text, prior), models, strict=True):
                    reference = q.torch.cat(model(*args), dim=1)[0]
                    q.torch.testing.assert_close(q.torch.tensor(actual), reference,
                                                 rtol=0, atol=q.TOLERANCE)
                self.assertEqual(native.votes(text, prior), [m.read(text, prior) for m in models])
