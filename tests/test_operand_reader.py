"""Synthetic tests for operand selection. No archives or checkpoints needed."""

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


if importlib.util.find_spec("torch"):
    import torch

    experiments = Path(__file__).resolve().parents[1] / "experiments"
    with patch.object(sys, "path", [str(experiments), *sys.path]):
        import operand_reader as reader
        from word_problem_pairs import extract


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires torch")
class OperandReaderTest(unittest.TestCase):
    def test_partition_deduplicates_and_discards_conflicting_groups(self):
        def record(noun, pair=(0, 1)):
            return (noun, "<num>", "and", "<num>", "and", "<num>"), pair

        apples, plums, eggs = map(record, ("apples", "plums", "eggs"))
        # Even a majority label must not rescue the conflicting group.
        records = [apples, plums, eggs, apples, eggs, record("eggs", (0, 2)), plums]
        train, evaluation, counts = reader.partition(records)
        self.assertEqual(train, [apples])
        self.assertEqual(evaluation, [plums])
        self.assertEqual(
            counts,
            dict(eligible=7, groups=3, conflicts=1, training=1, evaluation=1),
        )
        self.assertEqual(
            reader.partition(reversed(records)), (train, evaluation, counts)
        )

    def test_encoding_is_independent_of_label(self):
        question = "Buy 2 packs of 3 for 5 coins."
        records = [extract(question, answer) for answer in ("<<2*3=6>>", "<<5*2=10>>")]
        (words, first), (same_words, second) = records
        self.assertEqual((first, second), ((0, 1), (0, 2)))
        self.assertEqual(words, same_words)
        self.assertEqual(reader.choices(words), [(0, 1), (0, 2), (1, 2)])
        vocab = reader.vocabulary(records)
        ids, candidates = reader.encode([words, same_words], vocab)
        self.assertTrue(torch.equal(ids[0], ids[1]))
        # Pair labels index mentions, whereas the encoder indexes tokens.
        self.assertEqual(candidates.tolist(), [[[1, 4], [1, 6], [4, 6]]] * 2)

    def test_positions_control_ignores_word_substitutions(self):
        sentences = [
            ("buy", "<num>", "at", "<num>", "for", "<num>"),
            ("sell", "<num>", "by", "<num>", "plus", "<num>"),
        ]
        vocab = {
            w: i
            for i, w in enumerate(
                ("<num>", "buy", "at", "for", "sell", "by", "plus"), 2
            )
        }
        ids, candidates = reader.encode(sentences, vocab)
        self.assertFalse(torch.equal(ids[0], ids[1]))
        self.assertTrue(torch.equal(candidates[0], candidates[1]))
        with torch.random.fork_rng(devices=[]), torch.inference_mode():
            control = reader.Reader(vocab, "positions").eval()
            # Check that the control preserves mention locations and padding,
            # so a constant predictor would not satisfy this test.
            with patch.object(
                control.embed, "forward", wraps=control.embed.forward
            ) as embed:
                scores = control(ids, candidates)
            embedded_ids = embed.call_args.args[0]
            self.assertEqual(embedded_ids[:, :7].tolist(), [[1, 2, 1, 2, 1, 2, 0]] * 2)
            torch.testing.assert_close(scores[0], scores[1])

    def test_padded_pairs_cannot_win_or_receive_probability(self):
        short = ("<num>", "and", "<num>", "and", "<num>")
        long = short + ("and", "<num>")
        vocab = {"<num>": 2, "and": 3}
        ids, candidates = reader.encode([short, long], vocab)
        self.assertEqual(candidates.shape, (2, 6, 2))
        self.assertEqual(candidates[0, 3:].tolist(), [[-1, -1]] * 3)
        with torch.random.fork_rng(devices=[]), torch.inference_mode():
            for architecture in ("positions", "gru", "window"):
                with self.subTest(architecture=architecture):
                    model = reader.Reader(vocab, architecture).eval()
                    scores = model(ids, candidates)
                    self.assertTrue(torch.isfinite(scores[0, :3]).all())
                    self.assertTrue(torch.isfinite(scores[1]).all())
                    self.assertTrue(torch.isneginf(scores[0, 3:]).all())
                    self.assertEqual(scores.softmax(1)[0, 3:].tolist(), [0.0] * 3)
                    self.assertIn(model.select([short, long])[0], reader.choices(short))
