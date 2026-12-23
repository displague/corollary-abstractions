"""Synthetic checks for the sparse reader. No study inputs or stored outputs."""

from collections import Counter
import json
from unittest import TestCase
from unittest.mock import patch

import torch

from experiments.owner_replay import observer_model as model, sparse_setup as setup


def training():
    return [model.fit.Example(text, act, kind, ()) for text, act, kind in (
        ("{owner} has {n} {item}", 0, "now"),
        ("{owner} has room for {n}", 0, "limit"),
        ("room room for {n}", model.fit.UNCONFIRMED, "limit"),
        ("change to {n}", 4, None),
        ("how many now", model.fit.IGNORE, "ask_now"),
        ("how much room", model.fit.IGNORE, "ask_limit"),
        ("{owner}", model.fit.IGNORE, "other"),
    )]


class SparseSetupTests(TestCase):
    def test_normalized_bits_include_empty_rows_repeated_tokens_and_bigrams(self):
        rows = [Counter(), model.features(["A", "a", "A", "7", "3"]),
                Counter({"z": 5, "a": 1}), Counter({"a": 0})]
        self.assertEqual(rows[1]["a a"], 2)
        self.assertEqual(rows[1]["[MASK]"], 2)
        words = sorted(set().union(*rows), reverse=True)
        for counts, vocab in ((rows, words), ([Counter(), Counter()], [])):
            expected = setup.legacy(counts, vocab)
            actual = model._sparse_matrix(counts, vocab)
            self.assertEqual(actual.dtype, torch.float64)
            self.assertTrue(torch.equal(actual.view(torch.int64), expected.view(torch.int64)))

    def test_construction_visits_only_existing_counts(self):
        class Counts(Counter):
            def get(self, *args):
                raise AssertionError("Scanned an absent feature")

        x = model._sparse_matrix([Counts(b=2), Counts()], ["a", "b", "c"])
        self.assertEqual(x.tolist(), [[0., 1., 0.], [0., 0., 0.]])

    def test_default_reader_preserves_document_frequency_weight_bits_and_decisions(self):
        with patch.object(model.fit, "examples", training):
            old = model.Sparse(_matrix=setup.legacy)
            new = model.Sparse()
        self.assertEqual(dict(new.frequency), dict(old.frequency))
        self.assertEqual(new.frequency["room"], 3)
        self.assertEqual(list(new.w), list(old.w))
        a, b = (torch.tensor(list(reader.w.values()), dtype=torch.float64) for reader in (new, old))
        self.assertTrue(torch.equal(a.view(torch.int64), b.view(torch.int64)))
        for tokens in ([], ["unseen"], ["HOW", "many", "now"], ["room", "room", "for", "11"]):
            self.assertEqual(old.scores(tokens), new.scores(tokens))

    def test_alternating_trials_exclude_warmups_and_check_all_evidence(self):
        with patch.object(model.fit, "examples", training):
            result = setup.compare([[], ["how", "many"], ["room", "room", "12"]])
        self.assertEqual(result, json.loads(json.dumps(result)))
        self.assertEqual([r["first"] for r in result["trials"]], ["legacy", "scatter"]*2 + ["legacy"])
        self.assertEqual(result["messages"], 3)
        self.assertEqual(result["evidence"]["rows"], len(training()))
        self.assertEqual(result["evidence"]["bytes"], 8*len(training())*result["evidence"]["columns"])

    def test_threshold_and_rejection_of_late_drift(self):
        samples = [(1, {}), (1000, {})]
        for i in range(5):
            samples.extend([(100, {}), (70, {})][::1 if i % 2 == 0 else -1])
        with patch.object(setup, "_sample", side_effect=samples):
            result = setup.compare([["text"]])
            self.assertTrue(result["prediction"])
            self.assertEqual(result["reduction"], .3)
        samples[-1] = (70, {"predictions_sha256": "changed"})
        with patch.object(setup, "_sample", side_effect=samples):
            with self.assertRaisesRegex(ValueError, "Changed sparse evidence"):
                setup.compare([["text"]])
