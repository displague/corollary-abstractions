"""Controls on the opt-in shape cache, without a real WRITE fixture."""
import unittest
from unittest.mock import patch

from experiments.shape_reuse import ArrangementBlocks, MATCH, ShapeStrings, alpha_key


def tree(text):
    return MATCH.canonicalize(MATCH.Parser(MATCH.tokenize(text)).parse())


class ShapeReuseTests(unittest.TestCase):
    def test_renaming_retains_recurrence_and_explicit_calls_bypass(self):
        cache = ShapeStrings()
        left, renamed, different = map(tree, ("A + B = A", "X + Y = X", "A + A = B"))
        self.assertEqual(alpha_key(left), alpha_key(renamed))
        self.assertNotEqual(alpha_key(left), alpha_key(different))
        for node in (left, renamed, different):
            self.assertEqual(cache(node), MATCH.skeleton(node))
        self.assertNotEqual(cache(left), cache(different))
        self.assertEqual(cache.hits, 3)
        self.assertEqual(cache.misses, 2)
        self.assertEqual(cache(left, {}), MATCH.skeleton(left, {}))
        self.assertEqual(cache(left, commutative_calls=set()),
                         MATCH.skeleton(left, commutative_calls=set()))
        self.assertEqual(cache.hits, 3)

    def test_number_representation_and_above_budget_remain_distinct(self):
        integer = ("num", 1)
        floating = ("num", 1.0)
        self.assertNotEqual(alpha_key(integer), alpha_key(floating))
        cache = ShapeStrings()
        original = tree("A + B + C = B + A + C")
        renamed = tree("P + Q + R = Q + P + R")
        with patch.object(MATCH, "SHAPE_ARRANGEMENT_BUDGET", 1):
            self.assertIs(MATCH.shape_resort(original), original)
            self.assertEqual(cache(original), MATCH.skeleton(original))
            self.assertEqual(cache(renamed), MATCH.skeleton(renamed))
        self.assertEqual(cache(original), MATCH.skeleton(original))
        self.assertEqual(cache.misses, 2)
        self.assertEqual(cache.hits, 1)

    def test_invariant_blocks_preserve_exact_order_and_duplicates(self):
        examples = ("A + A = B + A", "F(A + B, C + D) = F(B + A, D + C)",
                    "A + B + C = A + C + B", "(A = B) + (B = A) = C", "1 + 1.0 = A")
        for calls in (set(), {"F"}, MATCH.COMMUTATIVE_CALL_HEADS):
            for example in examples:
                with self.subTest(calls=calls, example=example):
                    raw = MATCH.Parser(MATCH.tokenize(example)).parse()
                    node = MATCH.canonicalize(raw, calls)
                    original = MATCH._shape_arrangements(node, calls)
                    replacement = ArrangementBlocks()(node, calls)
                    self.assertEqual(repr(original), repr(replacement))
                    self.assertEqual(len(original), MATCH._arrangement_count(node, calls))

    def test_changed_shape_rules_get_new_keys(self):
        cache = ShapeStrings()
        node = tree("A + B = B + A")
        self.assertEqual(cache(node), MATCH.skeleton(node))
        with patch.object(MATCH, "COMMUTATIVE", set()):
            self.assertEqual(cache(node), MATCH.skeleton(node))
        with patch.object(MATCH, "SYMMETRIC_RELATIONS", set()):
            self.assertEqual(cache(node), MATCH.skeleton(node))
        with patch.object(MATCH, "COMMUTATIVE_CALL_HEADS", set()):
            self.assertEqual(cache(node), MATCH.skeleton(node))
        self.assertEqual(cache.misses, 4)
        self.assertEqual(cache(node), MATCH.skeleton(node))
        self.assertEqual(cache.hits, 1)
