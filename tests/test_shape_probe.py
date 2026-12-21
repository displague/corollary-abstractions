"""Controls for the untyped shape probe. No production substitutions."""
import unittest

from experiments import shape_probe as probe

match = probe.match


def tree(text):
    return match.canonicalize(match.Parser(match.tokenize(text)).parse())


class ShapeProbeTests(unittest.TestCase):
    def test_relation_binds_recurring_slots_left_to_right(self):
        node = tree("F(A = B, B = C, A, C) < G(C, B, A)")
        expected = "F⟨?0 = ?1, ?1 = ?2, ?0, ?2⟩ < G⟨?2, ?1, ?0⟩"
        self.assertEqual(match.render_skeleton(node), expected)
        self.assertEqual(probe.render_once(node), expected)
        self.assertEqual(probe.render_once(tree("C")), "?0")
        for candidate in match._shape_arrangements(node, match.COMMUTATIVE_CALL_HEADS):
            self.assertEqual(probe.render_once(candidate), match.render_skeleton(candidate))

    def test_slot_recurrence_breaks_tie_when_call_commutes(self):
        node = tree("A = MEET(B, A)")
        self.assertNotEqual(node, match.shape_resort(node))
        self.assertEqual(probe.shadow(node), tree("A = MEET(A, B)"))
        self.assertEqual(probe.shadow(node, set()), node)
        for calls in (None, set(), {"MEET"}):
            self.assertEqual(probe.shadow(node, calls), match.shape_resort(node, calls))

    def test_first_tied_order_preserves_slot_names_and_literal_types(self):
        for node in (tree("B = A"), tree("MEET(B, A)"),
                     tree("1.0 + 1"), tree("1 + 1.0")):
            first, second = match._shape_arrangements(node, match.COMMUTATIVE_CALL_HEADS)
            self.assertNotEqual(repr(first), repr(second))
            self.assertEqual(probe.render_once(first), probe.render_once(second))
            self.assertEqual(repr(probe.shadow(node)), repr(first))
            self.assertEqual(repr(match.shape_resort(node)), repr(first))

    def test_double_digit_slots_lexical_order_and_wide_literal(self):
        node = tree("F(A,B,C,D,E,F,G,H,I,J,K,MEET(C,K), " + "9" * 421 + ")")
        self.assertEqual(probe.shadow(node), match.shape_resort(node))
        text = probe.render_once(probe.shadow(node))
        self.assertIn("MEET⟨?10, ?2⟩", text)
        self.assertIn("inf", text)

    def test_exact_budget_searches_and_larger_input_falls_back(self):
        def many(n):
            return tree("F(A, " + ", ".join(["MEET(B, A)"] * n) + ")")

        node = many(12)
        self.assertEqual(match._arrangement_count(node, match.COMMUTATIVE_CALL_HEADS), 4096)
        expected = match.shape_resort(node)
        self.assertNotEqual(expected, node)
        self.assertEqual(probe.shadow(node), expected)
        large = many(13)
        self.assertIs(match.shape_resort(large), large)
        self.assertIs(probe.shadow(large), large)
