"""Check the retained measurements and binary-gate bridge without a local DLL."""
import ctypes as c
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def digest(path):
    return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


class ReplayTests(unittest.TestCase):
    def test_receipt_covers_the_writers_and_all_lengths(self):
        report = json.loads((ROOT/"results/inquiry_native.json").read_bytes())
        self.assertEqual(report["fits"], digest(ROOT/"results/typed_fit.json"))
        self.assertEqual(report["seeds"], [11, 23, 47])
        self.assertEqual(report["threads"], 1)
        self.assertEqual(report["warm_repeats"], 8)
        self.assertEqual(report["tolerance"], 1e-4)
        self.assertEqual(len(report["qualification_max_abs"]), 3)
        self.assertLessEqual(max(report["qualification_max_abs"]), 1e-4)
        self.assertEqual(report["controls"], dict(forced_retries=12, rejected_inputs=6,
                                                  tag_tie_retries=0))
        self.assertEqual(set(report["setup_ms"]), {"typed", "panel", "native"})
        self.assertGreater(min(report["setup_ms"].values()), 0)
        groups = report["results"]
        counts = {"observation_blind": (112, 1224, 115), "event_blind": (48, 676, 75),
                  "event_second": (48, 558, 49), "synthetic": (96, sum(range(1, 97)), 142)}
        self.assertEqual(groups.keys(), counts.keys())
        for name, (cases, tokens, positive) in counts.items():
            row = groups[name]
            if name != "synthetic":
                self.assertEqual(row["input_sha256"], digest(ROOT/(name+".json")))
            self.assertEqual((row["cases"], row["tokens"]), (cases, tokens))
            self.assertEqual((row["positives"], row["negatives"]), (positive, 3*cases-positive))
            self.assertEqual(len(row["max_abs"]), 3)
            self.assertLessEqual(max(row["max_abs"]), 1e-4)
            self.assertEqual(row["calls_per_method"], cases*25)
            for k in ("mismatches", "native_retries", "panel_retries", "packed_retries"):
                self.assertEqual(row[k], 0)
            self.assertEqual(len(row["warm_rounds"]), 3)
            for times in (row["initial"], *row["warm_rounds"]):
                self.assertEqual(set(times), {"typed", "panel", "native", "packed"})
                for arm in times.values():
                    self.assertGreater(arm["median_us"], 0)
                    self.assertGreaterEqual(arm["p95_us"], arm["median_us"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class InquiryTests(unittest.TestCase):
    def setUp(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inquiry_native as inquiry
        self.i = inquiry
        torch = inquiry.torch
        self.models = []
        self.words = ("2", "apples", "?", "three")
        self.expected = [False, True, False]
        with torch.random.fork_rng(devices=[]), torch.no_grad():
            for seed, gate in zip(inquiry.reader.SEEDS, self.expected, strict=True):
                model = inquiry.reader.Reader({"apples": 3}, False, seed).eval()
                for p in model.parameters():
                    p.zero_()
                model.good.bias[int(gate)] = 1.
                self.models.append(model)
        self.load = self.enterContext(patch.object(c, "CDLL"))
        self.call = self.load.return_value.corollary_inquiry_v1
        self.call.side_effect = self.scores

    def scores(self, weights, ids):
        # All three synthetic fits have zero kernels and known final biases.
        result = self.i.Scores()
        if weights is None or ids is None or not ids[0]:
            result.status = 1
            return result
        result.length = sum(map(bool, ids))
        for row, w in zip(result.good, weights, strict=True):
            row[:] = w.body[-102:-100]
        return result

    def test_typed_control_shares_one_cpu_tensor_and_never_runs_tags(self):
        i = self.i
        self.assertEqual(c.sizeof(i.Scores), 32)
        shared = i.typed(self.models)
        self.load.assert_not_called()
        convolution = i.torch.nn.Conv1d.forward

        def without_tags(layer, x):
            self.assertEqual(layer.kernel_size, (5,))
            return convolution(layer, x)

        with patch.object(i.torch.nn.Conv1d, "forward", without_tags), \
                patch.object(i.torch, "tensor", wraps=i.torch.tensor) as tensor:
            self.assertEqual(shared(self.words), self.expected)
        tensor.assert_called_once()
        self.assertEqual(tensor.call_args.kwargs, dict(dtype=i.torch.long, device="cpu"))
        self.assertEqual(tensor.call_args.args[0][0], [1, 3, 2, 1]+[0]*92)
        for m in self.models:
            m.blind = True
        self.assertEqual(i._ids(self.words, self.models[0])[:4], [1, 2, 2, 1])

    def test_reject_wrong_models_before_loading_and_probe_the_last_fit(self):
        i = self.i
        for fits in (self.models[:2], self.models*2):
            with self.assertRaises(ValueError):
                i.qualify(fits, __file__)
        for key, change in (("blind", True), ("vocab", {"oranges": 3}), ("training", True)):
            with patch.object(self.models[2], key, change), self.assertRaises(ValueError):
                i.qualify(self.models, __file__)
        self.load.assert_not_called()

        def broken(weights, ids):
            scores = self.scores(weights, ids)
            if scores.length == 95:
                scores.good[2][0] += .01
            return scores

        self.call.side_effect = broken
        with self.assertRaisesRegex(ValueError, "score error"):
            i.qualify(self.models, __file__)

    def test_bad_words_rejected_before_native_call(self):
        gates = self.i.qualify(self.models, __file__)
        self.call.reset_mock()
        for words in ((), ("?",)*97, None, "?", [None], [""], [1]):
            with self.assertRaises(ValueError):
                gates(words)
        self.call.assert_not_called()
        self.assertEqual((gates.calls, gates.fallbacks), (0, 0))

    def test_invalid_or_uncertain_call_discards_every_vote_and_retries_frozen_fits(self):
        gates = self.i.qualify(self.models, __file__)
        self.assertEqual(gates(self.words), self.expected)
        self.assertEqual((gates.calls, gates.fallbacks), (1, 0))
        self.assertEqual(self.call.call_args.args[1][:5], [1, 3, 2, 1, 0])
        with self.i.torch.no_grad():
            for model in self.models:
                model.good.bias.zero_()
                model.vocab.clear()
        self.call.side_effect = None
        for j, fault in enumerate(("status", "length", "type", 0., 1e-4, 2e-4,
                                   float("nan"), float("inf"), 4e16, "os"), 1):
            bad = self.scores(*self.call.call_args.args)
            bad.good[0][:] = [0., 1.]  # Clear but wrong. Must be discarded.
            if fault == "status":
                bad.status = 1
            elif fault == "length":
                bad.length += 1
            elif fault == "type":
                bad = None
            elif fault == "os":
                self.call.side_effect = OSError
            else:
                bad.good[2][:] = [fault, 0.]
            self.call.return_value = bad
            with self.subTest(fault=fault):
                self.assertEqual(gates(self.words), self.expected)
                self.assertEqual((gates.calls, gates.fallbacks), (j+1, j))

    def test_tied_gate_falls_back_to_first_class_and_clear_gate_does_not(self):
        for margin, retries in ((0., 1), (2.1e-4, 0)):
            with self.i.torch.no_grad():
                self.models[1].good.bias[1] = margin
            gates = self.i.qualify(self.models, __file__)
            self.assertEqual(gates(self.words), [False, bool(margin), False])
            self.assertEqual(gates.fallbacks, retries)
