"""Unit tests for ADR 0214 observer_attachment raw-text features and model bounds."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1] / "experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ObserverAttachmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(ROOT), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import observer_attachment
        cls.mod = observer_attachment

    def test_model_size_under_limit(self):
        model = self.mod.AttachmentScorer()
        params = sum(p.numel() for p in model.parameters())
        self.assertLess(params, 50_000)
        self.assertEqual(params, 10_337)

    def test_pair_features_use_raw_tokens_only(self):
        tokens = ["SLOT_0", "reported", "that", "SLOT_1", "won", "<num>", "boxes", "."]
        s_obs, c_obs = self.mod.pair_features(tokens, 0, 4, {0, 3})
        s_rec, c_rec = self.mod.pair_features(tokens, 3, 4, {0, 3})
        self.assertEqual(len(s_obs), self.mod.SCALAR_DIM)
        self.assertEqual(len(c_obs), self.mod.CTX_SLOTS)
        # Observer (0 -> 4) crosses complementizer + intervening entity; recipient (3 -> 4) does not.
        self.assertGreater(s_obs[10], s_rec[10])  # comps
        self.assertGreater(s_obs[14], s_rec[14])  # intervening_ent

    def test_every_inference_feature_nonzero_in_training(self):
        xs, xc, _ = self.mod.build_ewt_examples("train", max_sentences=1500)
        for col in range(self.mod.SCALAR_DIM):
            self.assertGreater(int((xs[:, col] != 0).sum().item()), 0, f"scalar feature {col} is all zero in train")
        self.assertGreater(int((xc == self.mod._hash_idx("SHAPE:SLOT")).sum().item()), 0)
        self.assertGreater(int((xc == self.mod._hash_idx("SHAPE:NUM")).sum().item()), 0)


if __name__ == "__main__":
    unittest.main()
