"""Synthetic address checks for the two training-time edits."""
from dataclasses import replace
from itertools import product
from random import Random
import unittest

from experiments.owner_replay import opening_fit, verbs_fit as v


DIRECT = v.fit.Example("{owner}'s {box} contains {n} {items}.", 0, "now", v.ROLES)
REVIEW = v.fit.Example(DIRECT.text + " I {mine} this but {judge} {theirs} that.",
                       v.ACTS.index("review_now"), "now", v.ROLES)
FLAGS = tuple(product((False, True), repeat=2))


class OpeningFitTest(unittest.TestCase):
    def test_unmodified_rendering_preserves_tokens_addresses_and_rng(self):
        for row in (DIRECT, REVIEW):
            baseline = Random(173)
            trial = Random(173)
            for _ in range(5):
                self.assertEqual(opening_fit.render(row, trial, context=False, modifiers=False),
                                 v.render(row, baseline))
            self.assertEqual(trial.getstate(), baseline.getstate())

    def test_masked_roles_stay_distinct_from_absent_roles(self):
        row = replace(DIRECT, supervised=("box", "mine"))
        for context, modifiers in FLAGS:
            tokens, positions = opening_fit.render(row, Random(4), context=context,
                                                    modifiers=modifiers)
            self.assertEqual(positions, [v.fit.IGNORE, tokens.index("contains"), 0, v.fit.IGNORE])

    def test_observation_addresses_follow_the_owner_and_noun_head(self):
        size = len(v.render(DIRECT, Random(0))[0])
        for context, modifiers in FLAGS:
            with self.subTest(context=context, modifiers=modifiers):
                lengths, wrapped = set(), set()
                for seed in range(48):
                    tokens, positions = opening_fit.render(DIRECT, Random(seed), context=context,
                                                            modifiers=modifiers)
                    # The index of the following token is the one-based address of its predecessor.
                    # An earlier contraction (I've) also contains an apostrophe.
                    owner, box = tokens.index("s")-1, tokens.index("contains")
                    self.assertEqual(tokens[owner], "'")
                    self.assertEqual(v.learn.tokenize(" ".join(tokens)), tokens)
                    self.assertEqual(positions, [owner, box, 0, 0])
                    count = box - owner - 3  # Allow for the apostrophe and possessive s.
                    lengths.add(count)
                    wrapped.add(len(tokens) > size + count)
                self.assertEqual(lengths, {0, 1, 2} if modifiers else {0})
                self.assertEqual(wrapped, {False, True} if context else {False})

    def test_review_addresses_follow_both_verbs_across_insertions(self):
        for context, modifiers in FLAGS:
            with self.subTest(context=context, modifiers=modifiers):
                gaps = set()
                for seed in range(48):
                    tokens, positions = opening_fit.render(REVIEW, Random(seed), context=context,
                                                            modifiers=modifiers)
                    mine, theirs = tokens.index("this"), tokens.index("that")
                    self.assertEqual(positions, [tokens.index("'"), tokens.index("contains"),
                                                 mine, theirs])
                    gaps.add((mine > tokens.index("I") + 2, theirs > tokens.index("but") + 3))
                if context:
                    self.assertTrue({(True, False), (False, True), (True, True)} <= gaps)
                else:
                    self.assertEqual(gaps, {(False, False)})

    def test_full_line_keeps_every_token_and_address(self):
        size = len(v.render(REVIEW, Random(0))[0])
        full = replace(REVIEW, text=REVIEW.text + " spare" * (v.learn.WIDTH - 1 - size))
        for context, modifiers in FLAGS:
            for seed in range(8):
                actual = opening_fit.render(full, Random(seed), context=context, modifiers=modifiers)
                self.assertEqual(actual, v.render(full, Random(seed)))
            with self.assertRaises(ValueError):
                opening_fit.render(replace(full, text=full.text + " extra"), Random(0),
                                   context=context, modifiers=modifiers)
