"""Isolated checks on invented inputs. No training archive or saved fit is needed."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

try:
    import torch
except ModuleNotFoundError as exc:
    if exc.name != "torch":
        raise
    raise unittest.SkipTest("requires Torch") from exc

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1] / "experiments"), *sys.path]):
    import train_addresses as reader


FACTS = "Rilo has 9 coins. Veka has 4 coins. "
FORWARD = FACTS + "Compare Rilo with Veka."
REVERSE = FACTS + "Compare Veka with Rilo."
VOCAB = {reader.NUM: 2}


class AddressFeatures(unittest.TestCase):
    def test_only_query_separates_reversed_unknowns(self):
        a, b = reader.prepare(FORWARD), reader.prepare(REVERSE)
        for arm in reader.ARMS:
            left = reader.encode_one(a, VOCAB, arm)
            right = reader.encode_one(b, VOCAB, arm)
            self.assertEqual(left == right, arm != "query")
            ids, features, positions, links = reader.base.encode_one(a, VOCAB, "words")
            self.assertEqual((left[0], [row[:-2] for row in left[1]], *left[2:]),
                             (ids, features, positions, links))
            self.assertTrue(all(row[-2:] == (0., 0.) for row in left[1][a[1]:]))
            expected = ((0., 0.), (0., 0.)) if arm == "zero" else ((1., 0.), (0., 1.))
            self.assertEqual((left[1][0][-2:], left[1][4][-2:]), expected)
            self.assertEqual((right[1][0][-2:], right[1][4][-2:]),
                             expected[::-1] if arm == "query" else expected)

    def test_anonymous_and_value_independent(self):
        other = FORWARD.replace("Rilo", "Yenni").replace("Veka", "Taru")
        other = other.replace("9", "113").replace("4", "113")
        for arm in reader.ARMS:
            self.assertEqual(reader.encode_one(reader.prepare(other), VOCAB, arm),
                             reader.encode_one(reader.prepare(FORWARD), VOCAB, arm))

    def test_first_last_distinct_shared_types_and_masked_cells(self):
        sample = reader.prepare(FACTS + "Compare Rilo and Veka with 3 coins for Rilo.")
        features = reader.encode_one(sample, VOCAB, "query")[1]
        self.assertEqual(features[0][-2:], (1., 1.))
        self.assertEqual(features[4][-2:], (.5, 0.))
        self.assertEqual(features[3][-2:], (0., .5))
        self.assertEqual(features[7][-2:], (0., .5))
        self.assertTrue(all(features[i][-2:] == (0., 0.) for i in sample[0].positions))
        for raw in (FACTS + "Who wins?", "Compare 9 coins with 4 coins."):
            rows = reader.encode_one(reader.prepare(raw), VOCAB, "query")[1]
            self.assertTrue(all(row[-2:] == (0., 0.) for row in rows))
        sample = reader.prepare(FACTS + "Where is Veka?")
        self.assertEqual(reader.encode_one(sample, VOCAB, "query")[1][4][-2:], (1., 1.))


class AddressReader(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)

    def test_initial_output_and_random_draws_match_original(self):
        samples = [reader.prepare(raw) for raw in (FORWARD, REVERSE)]
        def count(model):
            return sum(p.numel() for p in model.parameters())

        with torch.random.fork_rng(devices=[]), torch.no_grad():
            torch.random.default_generator.manual_seed(11)
            old = reader.base.Reader(VOCAB, "words", 11)
            first = old(*reader.base.encode(samples, VOCAB, "words"))
            draws = torch.get_rng_state()
            for arm in reader.ARMS:
                torch.random.default_generator.manual_seed(11)
                model = reader.Reader(VOCAB, arm, 11)
                self.assertEqual(count(model) - count(old), 320)
                torch.testing.assert_close(first, model(*reader.encode(samples, VOCAB, arm)))
                self.assertTrue(torch.equal(draws, torch.get_rng_state()))

    def test_tiny_update_round_trip_and_predictions(self):
        rows = [(FORWARD, (1, 0, 1)), (REVERSE, (1, 1, 0))]
        samples = [reader.prepare(raw) for raw, _ in rows]
        with patch.object(reader, "EPOCHS", 1):
            model = reader.train(rows, "query", 11)
        self.assertGreater(model.local.weight[:, -2:].count_nonzero().item(), 0)
        with TemporaryDirectory() as temp:
            path = Path(temp) / "model.pt"
            reader.save(model, path)
            with self.assertRaises(FileExistsError):
                reader.save(model, path)
            with self.assertRaises(ValueError):
                reader.load(path, "statement", 11)
            clone = reader.load(path, "query", 11)
            scores = clone.scores(samples)
            torch.testing.assert_close(scores, model.scores(samples))
            self.assertEqual(tuple(scores.shape), (2, 4, reader.SLOTS, reader.SLOTS))
            guesses = list(clone.predict_many(samples))
            self.assertEqual([reader._label(t, p) for (t, _), p in zip(samples, guesses, strict=True)],
                             scores.flatten(1).argmax(1).tolist())
            self.assertEqual(clone.predict(samples[0]), guesses[0])

    def test_manifest_checks_without_real_dataset_or_training(self):
        with TemporaryDirectory() as temp:
            directory, report = Path(temp) / "weights", Path(temp) / "manifest.json"
            with (
                patch.object(reader, "dataset", return_value=([], [], [], {})),
                patch.object(reader, "train", side_effect=lambda _, a, s: reader.Reader(VOCAB, a, s)),
                patch("builtins.print"),
            ):
                reader.fit(directory, report)
            with patch.object(reader, "dataset", side_effect=AssertionError):
                for d, r in ((directory, report.with_suffix(".new")), (directory / "child", report)):
                    with self.assertRaises(FileExistsError):
                        reader.fit(d, r)
                models = reader.load_all(directory, report)
                self.assertEqual(set(models), {f"{a}-{s}" for a in reader.ARMS for s in reader.SEEDS})
                path = directory / "statement-23.pt"
                contents = path.read_bytes()
                path.write_bytes(contents[:-1] + bytes([contents[-1] ^ 1]))
                with self.assertRaisesRegex(ValueError, "Changed address model"):
                    reader.load_all(directory, report)


if __name__ == "__main__":
    unittest.main()
