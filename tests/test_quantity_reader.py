"""Operand roles, identity and hypothetical state. No archives or weights."""

import importlib.util
import sys
from pathlib import Path
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from quantity_literals import parse


class LiteralTest(unittest.TestCase):
    def test_values_are_separate_from_language(self):
        a = parse("30 shapes, 5 pins per dozen shapes")
        b = parse("6 shapes, 8 pins per 10 shapes")
        self.assertEqual(a.words, b.words)
        self.assertEqual((30, 5, 12), a.values)
        self.assertEqual("pins", a.unit(1))
        self.assertEqual("shapes", a.unit(2))
        self.assertEqual(a.values, (30, 5, 12))
        for phrase in ("2.5 coins", "-1 cat", "3/4 of it", "4% bigger", "1 " * 11,
                       "word " * 130 + "3", "a discussion with no quantities"):
            self.assertIsNone(parse(phrase))


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires PyTorch")
class ReaderTest(unittest.TestCase):
    def test_identity_features_survive_unknown_words(self):
        from quantity_reader import features
        a = parse("20 zims. It takes 3 quids per dozen zims. How many quids?")
        b = parse("20 zims. It takes 3 quids per dozen quids. How many zims?")
        fa = features(a, None, {})
        fb = features(b, None, {})
        self.assertEqual(fa[0], fb[0])
        self.assertNotEqual(fa[1], fb[1])
        self.assertEqual(fa, features(parse("25 zims. It takes 4 quids per 8 zims. How many quids?"), None, {}))

    def test_program_and_target_must_both_agree(self):
        from quantity_reader import consensus, PASS
        a, b = Mock(), Mock()
        a.read.return_value = (("new", 0, 1, 2), 1)
        b.read.return_value = (("new", 0, 1, 2), 0)
        story = parse("30 shapes, 5 pins per 6 shapes")
        self.assertEqual(consensus([a, a, b], story), (PASS, -1))
        self.assertEqual(consensus([a, a, a], story), a.read.return_value)

    def test_separate_share_and_edit(self):
        from quantity_reader import Problem
        p = Problem(parse("30 shapes, 5 pins per 6 shapes"), ("new", 0, 1, 2), 1)
        self.assertEqual(p.compute(12)[0], 10)
        self.assertEqual(p.edited(1, 4).compute()[0], 20)
        self.assertEqual(p.compute()[0], 25)
        with self.assertRaises(ValueError):
            p.edited(2, 0)
