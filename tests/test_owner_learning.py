"""Local reader contracts on invented words. No evaluation data needed."""

from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if find_spec("torch"):
    import torch
    from experiments.owner_choice import learn


@unittest.skipUnless(find_spec("torch"), "requires PyTorch")
class OwnerLearningTests(unittest.TestCase):
    def test_anonymous_features(self):
        vocab = {"can": 4, "hold": 5, "once": 6, "held": 7}
        def features(line, arm):
            return learn.encode(learn.tokenize(line), vocab, arm)

        a = "Nedra's vock can hold 6 plims."
        b = "Yoma’s velm can hold 8245 quibs."
        c = "Nedra's vock once held 6 plims."
        for arm in learn.ARMS:
            self.assertEqual(features(a, arm), features(b, arm))
        self.assertEqual(features(a, "shape"), features(c, "shape"))
        self.assertNotEqual(features(a, "words"), features(c, "words"))

    def test_saved_models_are_independent_and_frozen(self):
        with TemporaryDirectory() as path, patch.object(learn, "DIRECTORY", Path(path)):
            model = learn.Reader({"can": 4}, "words")
            learn.save(model, 11)
            a, b = learn.load("words", 11), learn.load("words", 11)
            self.assertFalse(a.training)
            self.assertEqual(a.vocab, model.vocab)
            for p, q, r in zip(model.parameters(), a.parameters(), b.parameters(), strict=True):
                self.assertFalse(q.requires_grad)
                self.assertTrue(torch.equal(p, q) and torch.equal(q, r))
                self.assertNotEqual(q.data_ptr(), r.data_ptr())
            with self.assertRaises(FileExistsError):
                learn.save(model, 11)

    def test_copy_addresses_and_reject_aliasing(self):
        reader = learn.Reader({}, "words")
        line = "809 plims fit in Nedra’s vock."
        scores = torch.zeros(1, len(learn.INTENTS))
        scores[0, learn.INTENTS.index("capacity")] = 1
        pointers = torch.zeros(1, learn.WIDTH, len(learn.ROLES))
        pointers[0, [5, 8, 2, 1], range(4)] = 1
        with patch.object(reader, "forward", return_value=(scores, pointers)):
            self.assertEqual(learn.predict(reader, line), ("capacity", "nedra", "vock", "plims", 809))
            pointers[0, 5, 1] = 2
            self.assertEqual(learn.predict(reader, line), learn.DECLINE)

    def test_trained_words_point_into_new_nouns(self):
        if not all((learn.DIRECTORY / f"words-{s}.pt").exists() for s in learn.SEEDS):
            self.skipTest("No local fitted words panel")
        for seed in learn.SEEDS:
            net = learn.load("words", seed)
            self.assertTrue({"nedra", "vock", "plims"}.isdisjoint(net.vocab))
            self.assertEqual(learn.predict(net, "Nedra’s vock can hold 809 plims."),
                             ("capacity", "nedra", "vock", "plims", 809))
            self.assertEqual(learn.predict(net, "How many plims fit in the vock?"),
                             ("ask", None, "vock", "plims", None))

    def test_retrieval_reads_training_features_and_copies_new_positions(self):
        from experiments.owner_choice.language import nearest
        tokens = learn.tokenize("Riva's ziv fits 7 pebs.")
        example = (tokens, (0, 1, 4, 7, 6))
        with patch.object(learn, "examples", return_value=[example, example]):
            index = nearest({"fits": 4})
        self.assertEqual(len(index.targets), 1)
        self.assertEqual(learn.predict(index, "Nedra's vock fits 19 plims."),
                         ("capacity", "nedra", "vock", "plims", 19))
        self.assertEqual(learn.predict(index, "Nedra"), learn.DECLINE)
