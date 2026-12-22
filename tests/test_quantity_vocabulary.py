"""Synthetic contrasts for the input projections in ADR 0066."""

from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT


MODES = ("original", "anonymous", "english", "combined", "spelling")


@unittest.skipUnless(find_spec("torch"), "optional quantity vocabulary diagnostic")
class QuantityVocabularyTests(unittest.TestCase):
    def setUp(self):
        from quantity_vocabulary import project
        self.project = project
        self.vocab = {"capacity": 3, "count": 4, "holds": 5, "eight": 6}
        # IDs in an unrelated vocabulary can overlap the originals and have gaps.
        self.extra = {"known": 3, "pending": 11, "capacity": 21, "eight": 22, "7": 23}

    def code(self, mode, tokens):
        return self.project(tokens, self.vocab, mode, self.extra)

    def test_original_matches_the_ordered_reader_and_every_mode_keeps_masking_and_padding(self):
        from quantity_target import encode
        tokens = ("capacity", "count", "holds", "eight", "7", "zero", "known", "dax")
        self.assertEqual(self.code("original", tokens), encode(tokens, self.vocab, "matched"))
        for mode in MODES:
            with self.subTest(mode=mode):
                code = self.code(mode, tokens)
                self.assertEqual(code[:6], (3, 4, 5, 2, 2, 2))
                self.assertEqual(code[len(tokens):], (0,)*(LIMIT-len(tokens)))
                self.assertEqual(code, self.code(mode, tokens[:3]+("31", "five", "9")+tokens[6:]))
                self.assertEqual(len(self.code(mode, ("count",)*LIMIT)), LIMIT)
        self.assertEqual(self.code("original", tokens)[6:8], (1, 1))
        self.assertEqual(self.code("english", tokens)[7], 1)

    def test_aliases_reset_with_each_text_and_preserve_only_the_equality_pattern(self):
        left = ("dax", "holds", "pran", "dax", "7")
        renamed = ("pran", "holds", "ziv", "pran", "4")
        changed = ("dax", "holds", "pran", "pran", "7")
        for mode in MODES:
            with self.subTest(mode=mode):
                first = self.code(mode, left)
                self.assertEqual(first[0], first[3])
                self.assertEqual(first == self.code(mode, renamed), mode != "spelling")
                self.assertEqual(first == self.code(mode, changed), mode in ("original", "english"))
                self.assertEqual(first, self.code(mode, left))
        for mode in ("anonymous", "combined"):
            self.assertEqual(self.code(mode, ("dax", "pran")), self.code(mode, ("pran", "dax")))
            self.assertEqual(self.code(mode, ("dax", "holds", "pran"))[:3:2],
                             self.code(mode, ("dax", "pran"))[:2])

    def test_english_and_turn_local_aliases_separate_independent_contrasts(self):
        cues = (("known", "pending"), ("pending", "known"))
        repeats = (("dax", "pran", "dax"), ("dax", "pran", "pran"))
        texts = [(x, "capacity", y, "count", *names, "7") for (x, y), names in product(cues, repeats)]
        original, extra = self.vocab.copy(), self.extra.copy()
        for mode, distinct in zip(MODES, (1, 2, 2, 4, 4), strict=True):
            with self.subTest(mode=mode):
                codes = [self.code(mode, tokens) for tokens in texts]
                self.assertEqual(len(set(codes)), distinct)
                self.assertEqual(codes[0] == codes[1], mode in ("original", "english"))
                self.assertEqual(codes[0] == codes[2], mode in ("original", "anonymous"))
        self.assertEqual((self.vocab, self.extra), (original, extra))

    def test_quartet_needing_both_distinctions_recovers_only_in_combined_and_spelling(self):
        from quantity_vocabulary import audit
        tasks = {"toy": [SimpleNamespace(text=f"{x} capacity {y} count dax pran {last} 7")
                         for x, y in (("known", "pending"), ("pending", "known"))
                         for last in ("dax", "pran")]}
        with patch("builtins.print"):
            scores = audit(tasks, self.vocab, self.extra)
        for mode in MODES:
            complete = mode in ("combined", "spelling")
            self.assertEqual(scores[mode]["bound"]["best"], 4 if complete else 2)
            self.assertEqual(scores[mode]["recovered"], ["toy"] if complete else [])

    def test_extra_ids_and_aliases_do_not_collide_with_reserved_or_original_ids(self):
        tokens = ("known", "pending", "dax", "pran", "known")
        reserved = {0, 1, 2, *self.vocab.values()}
        for mode in ("english", "combined"):
            code = self.code(mode, tokens)
            self.assertEqual(code[0], code[4])
            unique = code[:2] if mode == "english" else code[:4]
            self.assertEqual(len(set(unique)), len(unique))
            self.assertTrue(reserved.isdisjoint(unique))
        self.assertEqual(self.code("english", tokens)[:2], self.code("combined", tokens)[:2])

    def test_unknown_mode_and_out_of_range_lengths_are_rejected(self):
        with self.assertRaises(ValueError):
            self.code("other", ("dax", "holds", "7"))
        for tokens in ((), ("dax",)*(LIMIT+1)):
            with self.assertRaises(ValueError):
                self.code("combined", tokens)
