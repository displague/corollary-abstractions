"""Tiny supervised reader invariants. No archives, model fits or network needed."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import torch

HERE = Path(__file__).resolve().parents[1]/"experiments"
with patch.object(sys, "path", [str(HERE), *sys.path]):
    import role_reader as reader
    import role_trial
    from operation_reader import vocabulary
    import role_worlds


class Linked(unittest.TestCase):
    def setUp(self):
        self.raw = "Eli sold 15 mugs. Mo sold 7 mugs. Who sold more mugs, Eli or Mo?"
        self.sample = reader.base.prepare(self.raw)
        self.vocab = vocabulary([self.sample[0]])

    def test_all_features_are_magnitude_blind(self):
        changed = reader.base.prepare(self.raw.replace("15", "3").replace("7", "34"))
        for arm in reader.ARMS:
            self.assertEqual(reader.encode(self.sample, self.vocab, arm),
                             reader.encode(changed, self.vocab, arm))

    def test_links_are_identity_sensitive_for_unseen_names(self):
        swapped = reader.base.prepare(self.raw.replace("Eli or Mo", "Mo or Eli"))
        l = reader.encode(self.sample, {}, "linked")
        r = reader.encode(swapped, {}, "linked")
        self.assertEqual(l[:3], r[:3])
        self.assertNotEqual(l[3], r[3])
        for arm in ("zero", "context"):
            self.assertEqual(reader.encode(self.sample, {}, arm), reader.encode(swapped, {}, arm))

    def test_control_permutation_preserves_edge_weights(self):
        for text, _ in role_worlds.rows(count=6):
            sample = reader.base.prepare(text)
            a = reader.encode(sample, self.vocab, "linked")
            b = reader.encode(sample, self.vocab, "broken")
            self.assertEqual(sorted(a[-1]), sorted(b[-1]))

    def test_legality_and_trailing_padding(self):
        other = reader.base.prepare("Ten people waited outside for the owner. " + self.raw)
        with torch.random.fork_rng(devices=[]):
            model = reader.Reader(self.vocab, "linked", 11).eval()
        def scores(samples):
            return model(*reader.tensors(samples, self.vocab, "linked"))[0]
        with torch.inference_mode():
            logits = scores([self.sample])
            torch.testing.assert_close(logits, scores([self.sample, other]), atol=1e-5, rtol=1e-5)
            self.assertEqual(int(logits.isfinite().sum()), 7)
            self.assertTrue(logits[reader.MISSING].isfinite())
            self.assertTrue(logits[0].isneginf())

    def test_retained_unrouted_denominators(self):
        saved = json.loads((role_trial.RESULTS/"role_trial.json").read_bytes())
        self.assertEqual(saved["manifest"], role_trial.MANIFEST)
        self.assertEqual(set(saved["methods"]), {f"{arm}-{s}" for arm in reader.ARMS for s in reader.SEEDS})
        ref = json.loads((role_trial.RESULTS/"role_reference.json").read_bytes())
        for result in [*saved["methods"].values(), ref]:
            for name, count in (("fresh", 80), ("public", 1000)):
                summary = result[name]
                self.assertEqual(sum(summary[k] for k in ("right", "wrong", "unscored")), count)
            self.assertEqual(result["public"]["bound"]["total"], 755)
            self.assertEqual(result["public"]["groups"]["total"], 117)
            self.assertEqual(result["public"]["pairs"]["direction"]["total"], 63)
            self.assertEqual(result["fresh"]["controls"]["total"], 8)
