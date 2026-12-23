"""Independent tests for small reader inputs, supervision and contrast grading."""
from dataclasses import replace
from random import Random
import unittest
from unittest.mock import patch

from experiments.owner_replay import counted_fit as fit, counted_score as score
from experiments.owner_replay.counted_panels import Roles


class CountedFitTest(unittest.TestCase):
    def test_project_variants_use_no_external_or_opened_material(self):
        with patch.object(fit.fit, "opened", side_effect=AssertionError), \
                patch.object(fit, "external", side_effect=AssertionError):
            rows, stats = fit.examples("project")
            self.assertEqual((rows, stats), fit.examples(fit.FOLLOWUP))
        self.assertEqual((len(rows), len({r.text for r in rows})), (320, 319))
        self.assertEqual(len(fit.vocabulary()), 154)
        self.assertFalse(stats)
        with self.assertRaises(ValueError):
            fit.examples("dev")

    def test_modifier_stream_preserves_other_roles_and_sampling(self):
        left, right = Random(26), Random(26)
        sizes = set()
        for row in fit.project():
            x, a = fit.render(row, left, modifiers=False)
            y, b = fit.render(row, right, modifiers=True)
            self.assertEqual([x[p-1] for p in a], [y[q-1] for q in b])
            self.assertEqual(len(set(b)), 4)
            diff = len(y)-len(x)
            sizes.add(diff)
            self.assertEqual(y[:a[2]-1]+y[b[2]-1:], x)
            self.assertEqual(left.getstate(), right.getstate())
            self.assertLess(len(y), fit.learn.WIDTH)
        self.assertEqual(sizes, {0, 1, 2})

    def test_treebank_only_supervises_noun_and_amount(self):
        tokens = ("We", "bought", "6", "red", "hens")
        with patch.object(score.counted_ud, "load", return_value=([(tokens, 5)], {"kept": 1})) as load:
            rows, _ = fit.examples("ewt")
        load.assert_called_once_with("train")
        row, = rows
        skip = fit.fit.IGNORE
        self.assertEqual((row.supervised, row.act), (("item", "n"), skip))
        for mod in (False, True):
            self.assertEqual(fit.render(row, None, modifiers=mod), (tokens, [skip, skip, 5, 3]))
        with self.assertRaises(ValueError):
            fit.render(replace(row, head=3), None, modifiers=True)


class CountedScoreTest(unittest.TestCase):
    def setUp(self):
        self.words = ("Mia", "keeps", "3", "red", "hens", "in", "her", "coop")
        self.label = Roles("now", 1, 8, 5, 3)

    def test_known_positions_and_malformed_labels(self):
        pairs = [[" ".join(self.words)]*2]*16
        valid = [["Mia", "coop", "hens", "now"]]*32
        self.assertEqual(score.project(pairs, valid, True), [(self.words, self.label)]*32)
        for labels in (valid[:31], [["Mia", "coop", "coop", "now"]]*32,
                       [["Mia", "den", "hens", "now"]]*32, [["Mia", "coop", "hens", "guess"]]*32):
            with self.assertRaises(ValueError):
                score.project(pairs, labels, True)

    def test_suffix_control_excludes_words_before_amount(self):
        self.assertEqual(score.controls(self.words), dict(first=4, last=8, suffix=5))
        self.assertEqual(score.controls(("These", "3", "mice")), dict(first=3, last=3, suffix=None))
        self.assertEqual(score.masked(("These", "3")), score.masked(("these", "12")))
        with self.assertRaises(ValueError):
            score.controls(("2", "and", "3"))

    def test_whole_roles_require_a_container_and_a_counted_item(self):
        x = self.label
        guesses = [x, replace(x, box=0), replace(x, kind="limit"), replace(x, item=4),
                   replace(x, n=None), replace(x, item=None)]
        rows = [(self.words, x)]*len(guesses)
        m = score.score(rows, guesses, paired=True, roles=("owner", "box", "n", "kind"))
        self.assertEqual(m["item"], dict(right=4, wrong=1, abstained=1, both=1, total=6))
        self.assertEqual(m["both_roles"], dict(right=3, wrong=1, abstained=2, both=0, total=6))
        self.assertEqual(m["all"], dict(right=1, wrong=2, abstained=3, both=0, total=6))
        self.assertEqual(m["adjacent"]["total"], 0)
        with self.assertRaises(ValueError):
            score.score(rows, guesses[:-1], paired=True, roles=())
        with self.assertRaises(ValueError):
            score.count([True], paired=True)
