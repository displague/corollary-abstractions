"""ADR 0093. Keep the optional bridge offline. Approval stays in a temporary directory."""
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

ROOT = Path(__file__).resolve().parents[1]/"experiments"


class ResultTests(unittest.TestCase):
    def test_replays_include_reports_and_questions_and_match_default(self):
        folder = ROOT / "results"
        frozen = json.loads((folder/"expression_default.json").read_bytes())
        hashes = {k: v["outputs_sha256"] for k, v in frozen["tasks"].items()}
        transcripts = set()
        for name in ("participant_chat_cost", "participant_chat_strata"):
            data = json.loads((folder/f"{name}.json").read_bytes())
            self.assertEqual(data["public_hashes"], hashes)
            self.assertTrue(all(data["default_retained"].values()))
            modes = data["participants"]
            self.assertEqual(set(modes), {"full", "cached", "rust"})
            for result in modes.values():
                self.assertEqual(result["timings"]["overall"]["n"], 2544)
                self.assertEqual(result["scripts"], modes["full"]["scripts"])
                self.assertEqual(len(result["scripts"]["codes"]), 16)
                self.assertEqual(result["complete_pairs"], dict(direction=46, participant=20, alignment=12))
                transcripts.add(result["transcript_sha256"])
                if name.endswith("strata"):
                    self.assertEqual(result["timings"]["reports"]["n"], 576)
                    self.assertEqual(result["timings"]["questions"]["n"], 1728)
            self.assertGreater(modes["rust"]["calls"], modes["rust"]["fallback_total"])
        self.assertEqual(len(transcripts), 1)

    def test_whole_chat_replay_tracks_new_module(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import whole_chat
            self.assertIn("participant_native", whole_chat.SOURCES)

    def test_cost_report_covers_all_opened_inputs(self):
        report = json.loads((ROOT/"results"/"participant_cost.json").read_bytes())
        checks = report["checks"]
        self.assertEqual({k: v["inputs"] for k, v in checks.items()},
                         dict(direction=96, participant=96, alignment=96, linked=239))
        self.assertTrue(any(v["unseeded_mismatches"] for v in checks.values()))
        for row in checks.values():
            self.assertLessEqual(row["max_error"], 1e-4)
            for field in ("effective_mismatches", "panel_mismatches", "cached_mismatches"):
                self.assertEqual(row[field], 0)
        self.assertEqual(report["native_calls"], 3 * 527)
        self.assertLess(report["retries"], report["native_calls"])
        for mode in ("full", "cached", "rust"):
            self.assertEqual(report["ms"][mode]["n"], 3 * 527)


@unittest.skipUnless(find_spec("torch"), "Optional Torch reader")
class ParticipantNativeTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        import participant_native as p
        import participant_parity as parity
        self.p, self.parity = p, parity
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.receipt = directory/"approval.json"
        self.enterContext(patch.object(p, "stamp", return_value=self.receipt))

    def test_layout_and_no_load_without_exact_receipt(self):
        p = self.p
        self.assertEqual([c.sizeof(k) for k in (p.Weights, p.Turn, p.Scores)], [220596, 680, 2896])
        with patch.object(p, "Native") as load, patch.object(p, "receipt", return_value=b"current"):
            self.assertIsNone(p.select([]))
            self.receipt.write_bytes(b"stale")
            self.assertIsNone(p.select([]))
            load.assert_not_called()
            self.receipt.write_bytes(b"current")
            self.assertIs(p.select([]), load.return_value)
            load.side_effect = AttributeError("missing ABI")
            self.assertIsNone(p.select([]))

    def test_changed_inputs_or_fit_rejected_before_dll_load(self):
        p = self.p
        vocab = {f"word{i}": i+3 for i in range(152)}
        domains = {"spoken": (0,)*15}
        with p.torch.random.fork_rng(devices=[]):
            p.torch.random.default_generator.manual_seed(93)
            models = [p.reader.Reader(dict(vocab), domains).eval() for _ in range(3)]
        raw = b"".join(v.detach().numpy().tobytes() for m in models for v in m.parameters())
        pin = sha256(json.dumps(vocab, sort_keys=True).encode()+raw).hexdigest()
        with patch.object(p, "PIN", pin), patch.object(p.reader.lexicon, "load", return_value=dict(domains)), \
                patch.object(p.c, "CDLL") as launch:
            self.assertIsInstance(p.parameters(models), p.Weights)
            for bad in (models[:2], models[::-1]):
                with self.assertRaises(ValueError):
                    p.Native(bad)
            models[0].vocab["other"] = 4
            with self.assertRaises(ValueError):
                p.Native(models)
            del models[0].vocab["other"]
            domains["other"] = (1,)*15
            with self.assertRaises(ValueError):
                p.Native(models)
            del domains["other"]
            with p.torch.no_grad():
                models[1].gate.bias.add_(.25)
            with self.assertRaises(ValueError):
                p.Native(models)
            launch.assert_not_called()

    def test_bad_output_or_near_tie_retries_all_seeds(self):
        p = self.p
        turn = self.parity.request("Mira holds 8 eggs.")
        engine = object.__new__(p.Native)
        engine.models = [Mock(vocab={}, domains={}) for _ in range(3)]
        engine.weights = p.Weights()
        engine.calls = engine.fallbacks = 0
        expected = [m.classify.return_value for m in engine.models]
        end = 1+6*len(turn.tokens)
        for index, value in ((0, p.TOLERANCE/2), (7, 1-p.TOLERANCE), (end, 0.), (3, float("nan")),
                             (2, float("inf")), (5, -1e4), (None, 1)):
            output = p.Scores()
            for row in output.logits:
                row[0:7] = [1.]*7
                row[end:] = [-1e4]*(241-end)
            if index is None:
                output.status = value
            else:
                output.logits[2][index] = value
            engine.call = Mock(return_value=output)
            self.assertEqual(engine.votes(turn), expected)
        self.assertEqual((engine.calls, engine.fallbacks), (7, 7))
        for m in engine.models:
            self.assertEqual(m.classify.call_count, 7)

    def test_supported_turn_only_and_exact_vote(self):
        p = self.p
        proposal = p.Participants(2, 4, 3, 1, 0, 5)
        panel = p.reader.Panel([Mock() for _ in range(3)], wordnet=True)
        panel.native = Mock()
        panel.native.votes.return_value = [proposal, None, proposal]
        self.assertEqual(panel.classify(self.parity.request("Mira holds 8 eggs.")), proposal)
        panel.native.votes.return_value = [proposal, None, None]
        self.assertIsNone(panel.classify(self.parity.request("Mira holds 8 eggs.")))
        self.assertIsNone(panel.classify(self.parity.request("How many eggs?")))
        self.assertEqual(panel.native.votes.call_count, 2)

    @unittest.skipUnless(os.environ.get("COROLLARY_TEST_PARTICIPANT_BUILD") == "1",
                         "Set COROLLARY_TEST_PARTICIPANT_BUILD=1 for a trusted local build")
    def test_real_local_qualification_and_registered_path(self):
        p, parity = self.p, self.parity
        if not (p.BINARY.is_file() and all(p.reader.path(p.reader.ROOT, "external", s).is_file()
                                           for s in p.reader.SEEDS)):
            self.skipTest("Missing optional release build or checkpoints")
        try:
            p.reader.lexicon.load()
        except FileNotFoundError:
            self.skipTest("Missing optional local WordNet archive")
        threads = p.torch.get_num_threads()
        self.addCleanup(p.torch.set_num_threads, threads)
        p.torch.set_num_threads(1)
        checks = p.qualify()["synthetic"]
        self.assertEqual(checks["inputs"], 40)
        self.assertLess(checks["retries"], 40)
        registry = Mock()
        p.reader.register(registry, p.reader.ROOT)
        factory = next(c.args[-1] for c in registry.register.call_args_list if c.args[2] == "external")
        panel = factory()
        self.assertIsInstance(panel.native, p.Native)
        cached = parity.Cached(panel.models)
        plain = p.reader.Panel(panel.models, wordnet=True)
        for raw in ("Jo said the claim and Nora heard it. Milo has a glippet that holds 8 eggs.",
                    "Milo has a glippet that holds 8 eggs."):
            turn = parity.request(raw)
            self.assertEqual(panel.classify(turn), plain.classify(turn))
            self.assertEqual(cached.votes(turn), [m.classify(turn) for m in panel.models])
            self.assertEqual(panel.wordnet_trace(turn), plain.wordnet_trace(turn))
        self.assertEqual(panel.native.calls, 2)
        self.receipt.unlink()
        self.assertIsNone(factory().native)
