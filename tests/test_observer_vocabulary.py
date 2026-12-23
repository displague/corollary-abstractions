from collections import Counter
import json
import unittest

import torch

from experiments.owner_replay import observer_loss, observer_vocabulary as study
from experiments.owner_replay.observer_model import fit


class ExternalVocabularyTests(unittest.TestCase):
    def test_unrelated_words_cannot_use_their_own_labels(self):
        result = study.transfer(torch.eye(16))
        self.assertEqual((result["distinguishable"], result["ties"], result["complete"]), (8, 16, 0))
        self.assertEqual(result["at_least"], 256)

    def test_two_identical_orientations_have_two_perfect_reversals(self):
        x = torch.tensor([[1, 0], [0, 1]]*2)
        result = study.transfer(x)
        self.assertEqual((result["ordered"], result["complete"], result["right"]), (2, 2, 4))
        self.assertEqual((result["flips"], result["at_least"]), (4, 2))
        wrong = study.transfer(x[[0, 1, 3, 2]])
        self.assertEqual((wrong["wrong"], wrong["ties"], wrong["ordered"]), (4, 0, 0))

    def test_collisions_missing_and_invalid_features(self):
        result = study.transfer(torch.zeros(6, 2))
        self.assertEqual((result["ties"], result["distinguishable"]), (6, 0))
        near = torch.tensor([[0., 1.], [0., -1.], [1., 0.], [1., 1.e-13]], dtype=torch.float64)
        self.assertEqual(study.transfer(near)["scores"][0], [0., 0.])
        for x in (torch.zeros(1), torch.zeros(2, 4), torch.zeros(5, 2),
                  torch.zeros(18, 3), torch.full((4, 3), float("inf"))):
            with self.assertRaises(ValueError):
                study.transfer(x)
        lines = [["bag"], ["bag", "bag"], ["bags"]]
        for mode in ("trigrams", "identity"):
            a, b, c = study.features(lines, mode, None, None)
            self.assertTrue(torch.equal(2*a, b))
            self.assertFalse(torch.equal(a, c))
        domains = study.features(lines, "domains", {"bag": (1,)*study.lexicon.WIDTH}, None)
        self.assertTrue(torch.equal(domains[0]*2, domains[1]))
        self.assertFalse(domains[2].any())

    def test_contrasts_are_distinct_and_bound_to_the_training_vocabulary(self):
        pairs = observer_loss.CONTRASTS
        self.assertEqual(len({t for pair in pairs for t in pair}), 2*len(pairs))
        table = fit.vocabulary(list(fit.examples()))
        loss = json.loads((fit.ROOT/"observer_loss.json").read_bytes())
        self.assertEqual(loss["ledger"], observer_loss.model.PIN)
        counts = Counter()
        for row in loss["pairs"]:
            for arm in study.learn.ARMS:
                left, right = [study.learn.encode(study.learn.tokenize(s), table, arm) for s in row["lines"]]
                self.assertEqual(left != right, row["distinct"][arm])
            counts.update(row["distinct"])
        self.assertEqual(dict(counts), loss["distinguishable"])
        result = json.loads((fit.ROOT/"observer_vocabulary.json").read_bytes())
        self.assertEqual(tuple(map(tuple, result["pairs"])), pairs)
        for contexts in result["results"].values():
            for item in contexts.values():
                self.assertEqual(item["right"] + item["wrong"] + item["ties"], 16)
                self.assertEqual(item["complete"], sum(a > 1.e-10 and b < -1.e-10 for a, b in item["scores"]))
                self.assertLessEqual(item["at_least"], item["flips"])
