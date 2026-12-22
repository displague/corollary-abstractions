"""Synthetic role and checkpoint tests. No corpus, saved weights or network."""

import importlib.util
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


if importlib.util.find_spec("torch"):
    import torch

    experiments = Path(__file__).resolve().parents[1] / "experiments"
    with patch.object(sys, "path", [str(experiments), *sys.path]):
        import transfer_roles as reader


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires torch")
class TransferRolesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        cls.rows = [
            ("Mori sent 17 coins to Kena.", (1, 0, 5, 2, 3, -1)),
            ("Mori got 17 coins from Kena.", (1, 5, 0, 2, 3, -1)),
            ("Mori actually gave Kena 17 coins.", (1, 0, 3, 4, 5, -1)),
            ("Mori never gave Kena 17 coins.", (0, -1, -1, -1, -1, -1)),
            ("Mori could give Kena 17 coins.", (0, -1, -1, -1, -1, -1)),
            ("Mori reportedly gave Kena 17 coins.", (0, -1, -1, -1, -1, -1)),
            ("How much did Kena gain?", (2, -1, -1, -1, -1, 3)),
            ("How much did Kena eat?", (0, -1, -1, -1, -1, -1)),
        ]
        cls.full = reader.train(cls.rows * 30, 23)
        cls.blind = reader.train(cls.rows * 30, 23, blind=True)

    def test_pointer_offsets_and_amount_invariance(self):
        self.assertEqual(reader.tokens("Kena's 29 coins."),
                         ("Kena", "s", "29", "coins"))
        rows = [raw for raw, _ in self.rows]
        expected = [label for _, label in self.rows]
        self.assertEqual(self.full.predict_many(rows), expected)
        changed = [raw.replace("17", "980024") for raw in rows]
        self.assertEqual(self.full.predict_many(changed), expected)
        for model in (self.full, self.blind):
            features = reader._encode(
                [reader.tokens(rows[0]), reader.tokens(changed[0])], model.vocab, model.blind
            )
            for feature in features:
                self.assertTrue(torch.equal(feature[0], feature[1]))

    def test_blind_control_cannot_read_spelling_or_repetition(self):
        self.assertEqual(self.full.vocab, self.blind.vocab)
        rows = [raw for raw, _ in self.rows] + ["Mori sent 17 coins to Mori."]
        preds = self.blind.predict_many(rows)
        for group in (rows[:2] + rows[-1:], rows[2:6], rows[6:8]):
            features = reader._encode(list(map(reader.tokens, group)), self.blind.vocab, True)
            for feature in features:
                self.assertTrue(torch.equal(feature, feature[0].expand_as(feature)))
        self.assertEqual(len(set(preds[:2])), 1)
        self.assertEqual(len(set(preds[2:6])), 1)
        self.assertEqual(len(set(preds[6:8])), 1)
        self.assertEqual(preds[0], preds[-1])

    def test_invalid_and_unusable_input(self):
        self.assertEqual(self.full.predict_many([]), [])
        for raw in ("", "?!", "word " * (reader.WIDTH + 1), "0123"):
            self.assertEqual(self.full.predict(raw), reader.NONE)
        for label in [
            (1, 0, 5, 3, 2, -1),  # swapped amount and unit
            (1, 0, 0, 2, 3, -1),  # colliding people
            (2, -1, -1, -1, -1, 9),  # missing target
            (0, -1, -1, -1, -1, 1),  # unused role
        ]:
            with self.assertRaises(ValueError):
                reader.train([(self.rows[0][0], label)], 11)

    def test_safe_replay_and_corruption(self):
        samples = [raw for raw, _ in self.rows] * (reader.BATCH // len(self.rows) + 1)
        samples.insert(1, "")
        with TemporaryDirectory() as directory:
            for model in (self.full, self.blind):
                path = Path(directory) / f"roles-{model.blind}.pt"
                reader.save(model, path)
                with self.assertRaises(FileExistsError):
                    reader.save(model, path)
                loaded = reader.load(path)
                self.assertFalse(loaded.training)
                self.assertEqual(loaded.seed, model.seed)
                self.assertEqual(loaded.blind, model.blind)
                self.assertEqual(loaded.predict_many(iter(samples)), model.predict_many(samples))
            bundle = torch.load(path, map_location="cpu", weights_only=True)
            bundle["state"]["kind.bias"][0] = torch.nan
            torch.save(bundle, path)
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                reader.load(path)
            bundle["vocab"]["mori"] = 0
            torch.save(bundle, path)
            with self.assertRaisesRegex(ValueError, "Invalid"):
                reader.load(path)
