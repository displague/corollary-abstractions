"""Check the uncertainty experiment without training or downloading checkpoints."""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
if importlib.util.find_spec("torch") is None:
    raise unittest.SkipTest("the transfer experiment needs PyTorch")

import torch
import transfer_trial as trial
import transfer_views as data
from paired_episodes import episodes


class TransferTests(unittest.TestCase):
    def test_text_rule_and_oracle_bound(self):
        for row in episodes():
            self.assertEqual(data.mention(row.text, row.followup), row.retract)
        with self.assertRaises(ValueError):
            data.mention("Mass and speed", "Undo that.")
        for view in data.RELIABILITY:
            self.assertAlmostEqual(data.expected_accuracy(lambda x: (x[:, 0] > 0).long(), view),
                                   data.RELIABILITY[view][0])
            self.assertAlmostEqual(data.expected_accuracy(lambda x: data.likelihood(x, view), view),
                                   .867355)

    def test_splits_and_noisy_donors(self):
        views, gold, target, source, families, _ = data.dataset(23)
        rows = list(episodes("train"))
        self.assertEqual((len(target), len(source), len(families)), (128, 256, 192))
        self.assertEqual(sorted(source + target), list(range(384)))
        for n in data.BUDGETS:
            which = target[:n]
            self.assertEqual(gold[which].sum().item(), n // 2)
            self.assertEqual(set(Counter(rows[i].pair_id for i in which).values()),
                             {2} if n else set())
        for pairing, inputs in views.items():
            baseline = views["gold"]
            self.assertTrue(torch.equal(inputs["text"], baseline["text"]))
            self.assertTrue(torch.equal(inputs["sensor"][-192:], baseline["sensor"][-192:]))
            self.assertEqual(inputs["sensor"].shape, (576, 4))
            if pairing == "shuffled":
                hist = lambda x: Counter(map(tuple, x[source].tolist()))
                self.assertEqual(hist(inputs["sensor"]), hist(baseline["sensor"]))
            if pairing == "unrelated":
                for a, b in zip(source[::2], source[1::2], strict=True):
                    self.assertTrue(torch.equal(inputs["sensor"][a], inputs["sensor"][b]))
                    self.assertNotEqual(gold[a].item(), gold[b].item())

    def test_reference_contract_and_test_boundary(self):
        ref = json.loads((HERE / "results/transfer_trial.json").read_bytes())
        for seed in trial.SEEDS:
            views, gold, target, source, families, digest = data.dataset(seed)
            record = ref["seeds"][str(seed)]
            self.assertEqual(record["data"], digest)
            for view in data.RELIABILITY:
                self.assertEqual(record["controls"][view],
                                 data.controls(view, views["gold"][view][-192:], gold[-192:], families))
                for arm in trial.ARMS:
                    for acc in record["expected"][view][arm]:
                        self.assertLessEqual(max(acc), ref["optimal"][view])
            self.assertLess(max(source + target), len(gold) - len(families))

    def test_isolation_updates_input_but_blocks_core(self):
        with torch.random.fork_rng(devices=[]):
            m = trial.Reader()
            m(torch.ones(2, 4), isolate=True).sum().backward()
            self.assertIsNone(m.core.weight.grad)
            self.assertGreater(m.root.weight.grad.abs().sum().item(), 0)
            self.assertGreater(m.head.weight.grad.abs().sum().item(), 0)

    def test_checkpoint_contract_and_changed_component(self):
        contract = dict(spec=trial.SPEC, view="sensor")
        with TemporaryDirectory() as temp, torch.random.fork_rng(devices=[]):
            model = trial.Reader()
            file = Path(temp) / "standalone.pt"
            loaded = trial.save(file, model, contract)
            x = torch.ones(1, 4)
            self.assertTrue(torch.equal(loaded(x), model(x)))
            with self.assertRaises(ValueError):
                trial.restore(file, dict(contract, view="text"))
            with self.assertRaises(FileExistsError):
                trial.save(file, model, contract)
            bad = torch.load(file, weights_only=True)
            bad["state"]["core.weight"].zero_()
            torch.save(bad, file)
            with self.assertRaises(ValueError):
                trial.restore(file, contract)
