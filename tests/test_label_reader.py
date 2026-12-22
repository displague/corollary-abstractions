"""ADR 0067 controls using only invented tokens and in-memory tensors."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import request


VOCAB = {"the": 3, "holds": 4, "eight": 5, "8": 6}
ENGLISH = {"green": 4, "the": 5, "blue": 6, "eight": 7, "8": 8}
ARMS = ("baseline", "repeat", "english", "both")


def table():
    import torch
    rows = len(ENGLISH)+4
    return torch.arange(1, rows*24+1, dtype=torch.float32).reshape(rows, 24)/100


@unittest.skipUnless(find_spec("torch"), "optional repeated label readers")
class LabelReaderTests(unittest.TestCase):
    def test_only_enabled_channels_expose_words_and_neither_exposes_numbers(self):
        from label_reader import encode
        tokens = ("the", "mip", "the", "green", "mip", "holds", "8", "eight", "8", "the")
        base = (3, 1, 3, 1, 1, 4, 2, 2, 2, 3)
        external = (5, 0, 5, 4, 0, 0, 0, 0, 0, 5)
        earlier = (0, 0, 1, 0, 1, 0, 0, 0, 0, 1)
        later = (1, 1, 1, 0, 0, 0, 0, 0, 0, 0)
        zeros = (0,)*len(tokens)
        for arm in ARMS:
            repeat = arm in ("repeat", "both")
            rows = zip(base, external if arm in ("english", "both") else zeros,
                       earlier if repeat else zeros, later if repeat else zeros, strict=True)
            encoded = encode(tokens, VOCAB, arm, ENGLISH)
            self.assertEqual(encoded, tuple(rows)+((0, 0, 0, 0),)*(LIMIT-len(tokens)), arm)
            self.assertTrue(all(type(i) is int for row in encoded for i in row))
            changed = tokens[:6]+("zero", "41", "two")+tokens[9:]
            self.assertEqual(encoded, encode(changed, VOCAB, arm, ENGLISH), arm)

    def test_anonymous_swaps_need_equality_and_consistent_renaming_is_invisible(self):
        from label_reader import encode

        def pair(arm, first, second, measured):
            tokens = (first, "holds", second, "the", measured, "8")
            return encode(tokens, VOCAB, arm, ENGLISH)

        for arm in ARMS:
            a = pair(arm, "mip", "zog", "mip")
            self.assertEqual(a, pair(arm, "zog", "mip", "zog"), arm)
            self.assertEqual(a == pair(arm, "zog", "mip", "mip"), arm in ("baseline", "english"), arm)
            self.assertEqual(a == pair(arm, "green", "blue", "green"), arm in ("baseline", "repeat"), arm)

    def test_full_width_is_legal_but_never_truncate_a_repeat(self):
        from label_reader import encode
        tokens = ("mip",)+("the",)*(LIMIT-2)+("mip",)
        rows = encode(tokens, VOCAB, "repeat", ENGLISH)
        self.assertEqual((rows[0], rows[-1]), ((1, 0, 0, 1), (1, 0, 1, 0)))
        for words, arm in (((), "both"), (tokens+("mip",), "repeat"), (tokens, "other")):
            with self.assertRaises(ValueError):
                encode(words, VOCAB, arm, ENGLISH)

    def test_replay_table_is_detached_private_zero_masked_and_excluded_from_state(self):
        import torch
        from label_reader import Reader
        source = table().requires_grad_()
        for arm in ARMS:
            model = Reader(VOCAB, arm, ENGLISH, source)
            frozen = dict(model.named_buffers())["external"]
            self.assertNotIn("external", model.state_dict())
            self.assertFalse(frozen.requires_grad)
            self.assertFalse(frozen[0].any())
            if arm in ("english", "both"):
                self.assertNotEqual(source.data_ptr(), frozen.data_ptr())
                self.assertTrue(torch.equal(frozen[4:], source[4:]))
            else:
                self.assertFalse(frozen.any())
        self.assertTrue(torch.equal(source, table()))
        for invalid in (source[:, :-1], source[:-1], source.long(), torch.full_like(source, float("nan"))):
            with self.assertRaises(ValueError):
                Reader(VOCAB, "both", ENGLISH, invalid)
        for invalid in (dict(ENGLISH, green=3), dict(ENGLISH, green=4.0)):
            with self.assertRaises(ValueError):
                Reader(VOCAB, "english", invalid, source)

    def test_shared_weights_isolate_the_effect_of_each_signal_in_batched_inference(self):
        import torch
        from label_reader import Reader, encode
        samples = (("mip", "zog"), ("mip", "mip"), ("green", "zog"))
        scores = {}
        with torch.random.fork_rng(devices=[]), torch.inference_mode():
            torch.random.default_generator.manual_seed(11)
            weights = Reader(VOCAB, "baseline", ENGLISH, table()).state_dict()
            for arm in ARMS:
                model = Reader(VOCAB, arm, ENGLISH, table()).eval()
                model.load_state_dict(weights)
                batch = torch.tensor([encode(s, VOCAB, arm, ENGLISH) for s in samples])
                scores[arm] = model(batch)
                self.assertEqual(scores[arm].shape, (3, 6))
                self.assertTrue(torch.isfinite(scores[arm]).all())
        for arm in ARMS:
            torch.testing.assert_close(scores[arm][0], scores["baseline"][0])
        for index, active, inactive in ((1, "repeat", "english"), (2, "english", "repeat")):
            torch.testing.assert_close(scores["baseline"][index], scores[inactive][index])
            torch.testing.assert_close(scores["both"][index], scores[active][index])
            self.assertFalse(torch.allclose(scores["baseline"][index], scores[active][index]))

    def test_classify_uses_the_utterance_and_requires_valid_confident_scores(self):
        import torch
        from label_reader import Reader, encode
        from quantity_target import LABELS
        turn = request("The green mip holds eight green zogs.")
        model = Reader(VOCAB, "both", ENGLISH, table())
        n = len(LABELS)
        with patch.object(model, "forward") as forward:
            for i, label in enumerate(LABELS):
                for prob in (.799, .801):
                    scores = torch.full((1, n), (1-prob)/(n-1))
                    scores[0, i] = prob
                    forward.return_value = scores.log()
                    self.assertEqual(model.classify(turn), label if prob > .8 else None)
            # At the inclusive boundary the two nonzero probabilities have ratio 4:1.
            boundary = torch.full((1, n), -300.)
            boundary[0, :2] = torch.tensor([4., 1.]).log()
            forward.return_value = boundary
            self.assertEqual(model.classify(turn), LABELS[0])
            expected = torch.tensor([encode(turn.tokens, VOCAB, "both", ENGLISH)])
            torch.testing.assert_close(forward.call_args.args[0], expected)
            for invalid in (None, torch.zeros(n), torch.zeros(2, n), torch.zeros(1, n+1),
                            torch.zeros(1, n, dtype=torch.long), torch.full((1, n), float("inf")),
                            torch.full((1, n), float("nan"))):
                forward.return_value = invalid
                with self.assertRaises(ValueError):
                    model.classify(turn)

    def test_load_binds_replay_and_examples_to_the_requested_fit(self):
        import torch
        import label_reader as reader
        directory = Path("synthetic")/"readers"
        state = reader.Reader(VOCAB, "both", ENGLISH, table()).state_dict()
        saved = dict(version=1, arm="both", seed=11, labels=reader.LABELS, vocab=VOCAB,
                     replay="lexicon", examples="training", state=state)
        with patch.object(torch, "load", return_value=saved) as read, patch.object(
                reader, "replay", return_value=(ENGLISH, table(), "lexicon")) as replay:
            model = reader.load(directory, "both", 11, expected="training")
            read.assert_called_once_with(directory/"both-11.pt", weights_only=True, map_location="cpu")
            replay.assert_called_once_with(reader.DIRECTORY.parent, "both", 11)
            with self.assertRaises(ValueError):
                reader.load(directory, "both", 11, vocabulary=dict(zip(VOCAB, reversed(VOCAB.values()))))
            reader.load(directory, "both", 11, replay_root=directory.parent, vocabulary=VOCAB)
            replay.assert_called_with(directory.parent, "both", 11)
            self.assertFalse(model.training)
            self.assertTrue(torch.equal(model.external[4:], table()[4:]))
            bad = dict(state)
            bad["words.weight"] = torch.full_like(state["words.weight"], float("nan"))
            for change in (dict(replay=None), dict(replay="other"), dict(examples="other"),
                           dict(arm="repeat"), dict(seed=23), dict(labels=reader.LABELS[::-1]),
                           dict(state=bad), dict(vocab=dict(VOCAB, the=2))):
                read.return_value = dict(saved, **change)
                with self.assertRaises(ValueError):
                    reader.load(directory, "both", 11, expected="training")
