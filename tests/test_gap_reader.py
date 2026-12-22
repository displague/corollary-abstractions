"""Synthetic masked turns and pointer votes for ADR 0055."""

from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import request
from reader_registry import Registry
from report_vocabulary import Gap


@unittest.skipUnless(find_spec("torch"), "optional gap training")
class GapTrainingTests(unittest.TestCase):
    def test_only_reports_target_the_verb_in_either_order(self):
        from train_gap import WORD, group
        first, last, *controls = group(Random(35791))
        for turn, target in (first, last):
            self.assertEqual(target, turn.tokens.index(WORD))
        self.assertLess(first[1], first[0].tokens.index("7"))
        self.assertGreater(last[1], last[0].tokens.index("7"))
        self.assertTrue(any(WORD in turn.tokens for turn, _ in controls))
        self.assertEqual([target for _, target in controls], [LIMIT]*6)

    def test_conflicting_masked_labels_remove_the_whole_example(self):
        from train_gap import dataset, encode
        vocab = {"holds": 3}
        report = request("Ada brams 5 pins fit.")
        control = request("Bea packs 7 pens now.")
        other = request("The bin holds 5 pins, Ada brams.")
        fact = request("The bin holds 5 pins.")
        self.assertEqual(encode(report, vocab), encode(control, vocab))
        position = other.tokens.index("brams")
        groups = [[(report, 1), (other, position)], [(control, LIMIT), (fact, LIMIT)],
                  [(report, 1), (other, position)]]
        with patch("train_gap.group", side_effect=groups), redirect_stdout(None):
            rows = dataset(vocab, n=len(groups))
        self.assertEqual(rows, {encode(other, vocab): position, encode(fact, vocab): LIMIT})

    def test_a_known_word_cannot_be_a_positive_target(self):
        from train_gap import WORD, dataset
        with self.assertRaisesRegex(ValueError, "unknown word"):
            dataset({WORD: 3}, n=1)


@unittest.skipUnless(find_spec("torch"), "optional gap reader")
class GapReaderTests(unittest.TestCase):
    def setUp(self):
        import torch
        from gap_reader import Reader
        self.turn = request("Ada brams the bin holds 5 pins.")
        with torch.random.fork_rng(devices=[]):
            self.model = Reader({"holds": 3}).eval()

    def test_padding_has_no_probability_and_last_slot_is_available(self):
        import torch
        from gap_reader import encode
        inputs = [torch.tensor([v]) for v in encode(self.turn, self.model.vocab)]
        with torch.inference_mode():
            scores = self.model(*inputs).softmax(1)
        self.assertEqual(scores.shape, (1, LIMIT+1))
        self.assertEqual(scores[0, len(self.turn.tokens):LIMIT].sum().item(), 0.)
        self.assertGreater(scores[0, LIMIT].item(), 0.)

    def classify(self, index, confidence=.99, *, turn=None, invalid=None):
        import torch
        logits = torch.full((1, LIMIT+1), -100.)
        logits[0, 0 if index == LIMIT else LIMIT] = 0.
        logits[0, index] = torch.logit(torch.tensor(confidence))
        if invalid is not None:
            logits[0, 0] = invalid
        with patch.object(self.model, "forward", return_value=logits):
            return self.model.classify(self.turn if turn is None else turn)

    def test_confidence_includes_the_no_question_alternative(self):
        self.assertEqual(self.classify(1, .851), Gap(1))
        self.assertIsNone(self.classify(1, .849))
        self.assertIsNone(self.classify(LIMIT))

    def test_invalid_positions_abstain_even_when_confident(self):
        for word in ("holds", "5", "."):
            with self.subTest(word=word):
                self.assertIsNone(self.classify(self.turn.tokens.index(word)))
        self.assertIsNone(self.classify(len(self.turn.tokens)))
        for text in ("Ada brams brams 5 pins.", "Ada five pins.", "Ada "+"x"*49+" 5 pins."):
            with self.subTest(text=text):
                turn = request(text)
                self.assertIsNotNone(turn)
                self.assertIsNone(self.classify(1, turn=turn))

    def test_nonfinite_scores_cannot_trigger_a_question(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=value):
                self.assertIsNone(self.classify(1, invalid=value))


@unittest.skipUnless(find_spec("torch"), "optional gap panel")
class GapPanelTests(unittest.TestCase):
    def test_majority_must_identify_the_same_position(self):
        from gap_reader import Panel
        turn = request("Ada brams 5 pins.")
        models = [Mock(vocab={}) for _ in range(3)]
        panel = Panel(models)
        for votes, expected in (((None, 1, 1), Gap(1)), ((3, 1, 1), Gap(1)),
                                ((1, 3, None), None), ((1, None, None), None)):
            with self.subTest(votes=votes):
                for model, index in zip(models, votes, strict=True):
                    model.classify.return_value = Gap(index) if index is not None else None
                self.assertEqual(panel.classify(turn), expected)
        models[0].vocab = {"brams": 3}
        with self.assertRaisesRegex(ValueError, "vocabularies"):
            Panel(models)

    def test_individual_seed_loads_without_other_readers_and_panel_needs_all_three(self):
        import torch
        from gap_reader import Reader, load, register
        with TemporaryDirectory() as tmp, torch.random.fork_rng(devices=[]):
            root = Path(tmp)
            directory = root/"gap-readers"
            directory.mkdir()
            registry = Registry()
            register(registry, root)
            vocab = {"holds": 3}
            state = Reader(vocab).state_dict()
            for seed in (11, 23, 47):
                state["skip.bias"].fill_(seed)
                torch.save(dict(version=1, seed=seed, vocab=vocab, state=state),
                           directory/f"gap-{seed}.pt")
                if seed == 11:
                    self.assertEqual(load(directory, seed).skip.bias.item(), seed)
                    self.assertIsNone(registry.bind("report_gap", 1).load())
            panel = registry.bind("report_gap", 1).load()
            self.assertEqual([m.skip.bias.item() for m in panel.models], [11, 23, 47])
            self.assertTrue(all(not m.training for m in panel.models))

    def test_mismatched_checkpoint_metadata_is_rejected(self):
        from gap_reader import load
        for version, seed in ((2, 11), (1, 23)):
            with self.subTest(version=version, seed=seed), patch(
                    "gap_reader.torch.load", return_value=dict(version=version, seed=seed)):
                with self.assertRaisesRegex(ValueError, "checkpoint"):
                    load(Path("synthetic"), 11)
