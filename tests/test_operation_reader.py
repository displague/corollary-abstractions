"""Synthetic capacity and invariance checks. No corpus or network is needed."""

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
        import operation_reader as reader
        from quantity_literals import NUM, SLOTS, WIDTH, Text, parse


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires torch")
class OperationReaderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        cls.rows = [
            (parse(f"I see 15 objects and I want to {cue} 21 boxes of them"), label)
            for cue, label in [
                ("plus", (0, 0, 1)), ("minus", (1, 0, 1)), ("times", (2, 0, 1)),
                ("over", (3, 0, 1)), ("from", (1, 1, 0)), ("into", (3, 1, 0)),
            ]
        ]
        cls.full = reader.train(cls.rows * 30, 23)
        cls.blind = reader.train(cls.rows * 30, 23, blind=True)

    def test_six_way_capacity_and_matched_position_control(self):
        changed = [t.update(0, 37).update(1, 4) for t, _ in self.rows]
        labels = [p for _, p in self.rows]
        self.assertEqual(self.full.predict_many(changed), labels)
        self.assertEqual(len(set(self.blind.predict_many(changed))), 1)
        self.assertEqual(self.full.vocab, self.blind.vocab)
        self.assertEqual(self.full.predict_many([]), [])

    def test_unknown_word_repetition_is_visible_only_to_language_reader(self):
        texts = [parse("3 glippets and 7 glippets"), parse("3 glippets and 7 florps")]
        ids, features, positions, addresses = reader.encode(texts, self.full.vocab, False)
        self.assertTrue(torch.equal(ids[0], ids[1]))  # Both nouns are unknown.
        self.assertFalse(torch.equal(features[0], features[1]))
        self.assertEqual(positions[:, :2].tolist(), [[0, 3], [0, 3]])
        self.assertEqual(addresses[:, :2].tolist(), [[1, 1], [1, 2]])
        for feature in reader.encode(texts, self.blind.vocab, True):
            self.assertTrue(torch.equal(feature[0], feature[1]))

    def test_values_including_zero_never_change_input_or_legal_programs(self):
        texts = [parse("12 blocks and 12 coins"), parse("0 blocks and dozen coins")]
        for model in (self.full, self.blind):
            batch = reader.encode(texts, model.vocab, model.blind)
            for feature in batch:
                self.assertTrue(torch.equal(feature[0], feature[1]))
            with torch.inference_mode():
                scores = model(*batch)
            self.assertTrue(torch.equal(scores[0], scores[1]))
            self.assertTrue(torch.isfinite(scores[1, 3, 1, 0]))

    def test_only_valid_ordered_programs_can_receive_probability(self):
        texts = [parse(" and ".join(map(str, range(n)))) for n in range(2, SLOTS+1)]
        with torch.inference_mode():
            scores = self.full(*reader.encode(texts, self.full.vocab, False))
            probs = scores.flatten(1).softmax(1).reshape_as(scores)
        for t, row, probability in zip(texts, scores, probs, strict=True):
            n = len(t.positions)
            expected = {
                (op, i, j) for op in range(4) for i in range(n) for j in range(n)
                if i < j or (i > j and op in (1, 3))
            }
            self.assertEqual(set(map(tuple, torch.isfinite(row).nonzero().tolist())), expected)
            self.assertTrue((probability[~torch.isfinite(row)] == 0).all())
            self.assertIn(self.full.predict(t), expected)

    def test_bad_shapes_and_bad_labels_are_rejected(self):
        for text in [parse("1"), Text((NUM, NUM), (3,)), Text((NUM,)*(SLOTS+1), (4,)*(SLOTS+1)),
                     Text((NUM, NUM) + ("x",)*WIDTH, (4, 7))]:
            with self.assertRaises(ValueError):
                self.full.predict(text)
        for program in [(0, 1, 0), (2, 1, 0), (3, 0, 0), (4, 0, 1), (1, -1, 0), (1, 2, 0)]:
            with self.assertRaises(ValueError):
                reader.train([(self.rows[0][0], program)], 11)

    def test_checkpoint_replays_predictions_across_batches_and_rejects_damage(self):
        texts = [t for t, _ in self.rows] * (reader.BATCH // len(self.rows) + 1)
        with TemporaryDirectory() as directory:
            for model in (self.full, self.blind):
                path = Path(directory) / f"reader-{model.blind}.pt"
                reader.save(model, path)
                with self.assertRaises(FileExistsError):
                    reader.save(model, path)
                loaded = reader.load(path)
                self.assertEqual(loaded.blind, model.blind)
                self.assertEqual(loaded.seed, model.seed)
                self.assertEqual(loaded.predict_many(iter(texts)), model.predict_many(texts))
                self.assertFalse(loaded.training)
            bundle = torch.load(path, map_location="cpu", weights_only=True)
            bundle["state"]["head.bias"][0] = torch.nan
            torch.save(bundle, path)
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                reader.load(path)
            bundle["vocab"][NUM] = 0
            torch.save(bundle, path)
            with self.assertRaisesRegex(ValueError, "Invalid"):
                reader.load(path)
