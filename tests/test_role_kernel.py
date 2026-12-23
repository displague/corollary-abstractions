"""The batch-one role kernel requires neither the licensed data nor a DLL here."""
from dataclasses import replace
from importlib.util import find_spec
import json
from pathlib import Path
import unittest
from unittest.mock import patch


class Evidence(unittest.TestCase):
    def test_replay_checks_all_policies_and_controls(self):
        results = Path(__file__).resolve().parents[1]/"experiments/results"
        report = json.loads((results/"role_kernel.json").read_bytes())
        prior = json.loads((results/"role_features.json").read_bytes())
        for key in ("manifest", "seeds", "threads"):
            self.assertEqual(report[key], prior[key])
        self.assertEqual(report["inputs"]["SVAMP"], prior["inputs"]["SVAMP"])
        self.assertEqual((report["retries"], report["mismatches"]), (0, 0))
        audit = report["audit"]
        self.assertEqual(set(audit), {"words", "signed", "words_quorum", "signed_quorum"})
        self.assertEqual(audit["words"]["SVAMP"]["proposals_sha256"],
                         prior["coverage"]["SVAMP"]["proposals_sha256"])
        self.assertGreater(audit["signed"]["SVAMP"]["negative"], 0)
        self.assertLess(audit["words_quorum"]["SVAMP"]["proposals"],
                        audit["words"]["SVAMP"]["proposals"])
        self.assertGreater(report["checks"]["SVAMP"]["first_fit_disagreements"], 0)
        groups = {"SVAMP": 1000}
        for writer in ("first", "second"):
            for step in ("opening", "question", "joined"):
                groups[writer+"_"+step] = 24
        for rows in audit.values():
            self.assertEqual({name: r["texts"] for name, r in rows.items()}, groups)
            for name, row in rows.items():
                self.assertEqual(row["eligible"], 0 if name.endswith("question") else groups[name])
                self.assertEqual(row["eligible"], report["checks"][name]["eligible"])
                self.assertEqual(row["eligible"], row["proposals"]+row["missing"]+row["refused"])
        self.assertEqual(len(report["warm_rounds"]), 3)
        for trial in report["warm_rounds"]:
            for key in ("whole", "encoding", "forwards", "vote"):
                self.assertEqual(set(trial[key]), {"typed", "native", "typed_kernel", "native_kernel"})
                for row in trial[key].values():
                    self.assertGreaterEqual(row["p95_us"], row["median_us"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class KernelTests(unittest.TestCase):
    def setUp(self):
        from experiments import role_kernel as k
        self.k = k
        models = []
        with k.torch.random.fork_rng(devices=[]):
            for seed in k.roles.SEEDS:
                k.torch.random.default_generator.manual_seed(seed)
                model = k.roles.Reader({k.roles.NUM: 2, "xe": 3}, "linked", seed)
                models.append(model.eval().requires_grad_(False))
        self.panel = k.arithmetic._Panel("words", tuple(models))

    def test_all_slots_scores_and_seed_order_at_boundaries(self):
        k = self.k
        kernel = k.specialize(self.panel)
        for m in kernel.models:
            self.enterContext(patch.object(m.order, "forward", side_effect=AssertionError("recomputed")))
        examples = ["1 2", "xe 2 Ár 3. Ár xe?", "3 xe. 0", "4 "*10+"xe "*117+". xe?"]
        examples.extend(" ".join(f"{i} xe" for i in range(n))+". xe?" for n in range(2, 11))
        with k.torch.inference_mode():
            for raw in examples:
                sample = k.roles.base.prepare(raw)
                tensors = kernel.encoder.tensors(sample)
                scores = kernel._scores(sample, tensors)
                self.assertEqual(tuple(scores.shape), (3, k.roles.MISSING+1))
                for i, m in enumerate(self.panel.models):
                    expected = m(*k.roles.tensors([sample], m.vocab, m.arm))
                    self.assertTrue(k.torch.equal(scores[i], expected[0]))
                self.assertFalse(k.torch.equal(scores[0], scores[1]))
                self.assertEqual(kernel(raw), self.panel(raw))
        calls = kernel.encoder.calls
        for raw in ("Only 2", "1 and -3", "2 "*11, "1 2 "+"xe "*127):
            self.assertIsNone(kernel(raw))
        self.assertEqual(kernel.encoder.calls, calls)

    def test_signed_order_and_atomic_recovery(self):
        k = self.k
        for m in self.panel.models:
            for p in m.parameters():
                p.zero_()
            m.order.weight[0, 0] = 4.
            m.head.weight[1, 0] = 3.
            m.head.bias[0] = 4.
        raw = "3 then 8"
        signed = replace(self.panel, mode="signed", quorum=True)
        kernel = k.specialize(signed)
        expected = signed(raw)
        self.assertEqual((expected.value, expected.slots), (-5, (0, 1)))
        self.assertEqual(k.specialize(self.panel)(raw).value, 11)
        for m in signed.models:
            m.order.weight.zero_()
        self.assertNotEqual(signed(raw), expected)
        with patch.object(kernel.encoder, "_encode", side_effect=OSError("encoder rejected")):
            self.assertEqual(kernel(raw), expected)
            self.assertEqual(kernel.infer(raw), (-5, (1, 0, 1)))
        self.assertEqual((kernel.encoder.calls, kernel.encoder.fallbacks), (2, 2))

    def test_ties_quorum_and_missing_remain_distinct(self):
        k = self.k
        for m in self.panel.models:
            for p in m.parameters():
                p.zero_()
        self.assertEqual(k.specialize(self.panel).infer("2 3"), (None, None))
        for m in self.panel.models:
            m.head.bias[0] = .1
        self.assertEqual(k.specialize(self.panel)("2 3").value, 5)
        guarded = replace(self.panel, quorum=True)
        self.assertEqual(k.specialize(guarded).infer("2 3"), (None, None))
        for m in self.panel.models:
            m.missing.bias[0] = 10.
        missing = k.specialize(guarded)
        self.assertEqual(missing.infer("2 3"), ("missing", None))
        self.assertIsNone(missing("2 3"))

    def test_reject_unfrozen_inputs_and_changed_scores(self):
        k = self.k
        p = self.panel
        for other in (replace(p, mode="masked"), replace(p, models=p.models[::-1])):
            with self.assertRaises(ValueError):
                k.specialize(other)
        with patch.object(p.models[0].drop, "training", True), self.assertRaises(ValueError):
            k.specialize(p)
        with patch.object(k, "_masks", side_effect=lambda before, count: (before, before.unsqueeze(-1))), \
             self.assertRaises(ValueError):
            k.specialize(p)
        kernel = k.specialize(p)
        with k.torch.autocast("cpu"), self.assertRaises(ValueError):
            kernel("2 3")
        p.models[0].order.weight.requires_grad_(True)
        with self.assertRaises(ValueError):
            k.specialize(p)
