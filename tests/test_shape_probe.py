"""Differential checks for the production renderer and untyped probe."""
import unittest

from experiments import shape_probe as probe

match = probe.match


def tree(text):
    return match.canonicalize(match.Parser(match.tokenize(text)).parse())


def old_render(node, slot_class=None):
    """Recursive renderer at 6d1615c, including its discarded relation traversal."""
    indices: dict[str, int] = {}

    def render(n: tuple) -> str:
        kind = n[0]
        if kind == "num":
            return f"{match.format_num(n[1])}"
        if kind == "slot":
            idx = indices.setdefault(n[1], len(indices))
            if slot_class is None:
                return f"?{idx}"
            return f"?{idx}:{slot_class.get(n[1], 'V')}"
        head = n[1]
        inner = ", ".join(render(a) for a in n[2])
        if kind == "rel":
            lhs, rhs = (render(a) for a in n[2])
            return f"{lhs} {head} {rhs}"
        if kind == "op":
            return f"{head}({inner})"
        return f"{head}⟨{inner}⟩"

    return render(node)


class RendererTests(unittest.TestCase):
    def test_matches_old_renderer_with_and_without_slot_classes(self):
        for text in ("A", "P = MEET(A, P)", "F(A = B, B = C, A, C) < G(C, B, A)",
                     "F(1.5 + A, (B < A) = (P > A)) = G(B, P, A)"):
            node = tree(text)
            for classes in (None, {}, {"P": "P", "A": "constant"}):
                with self.subTest(text=text, classes=classes):
                    self.assertEqual(match.render_skeleton(node, classes),
                                     old_render(node, classes))
                    if classes is not None:
                        ordered = match.typed_resort(node, classes)
                        self.assertEqual(match.skeleton(node, classes),
                                         old_render(ordered, classes))

    def test_default_class_and_recurring_slots_across_nested_relations(self):
        node = tree("F(P = A, A) < G(A, P)")
        self.assertEqual(match.render_skeleton(node, {"P": "P"}),
                         "F⟨?0:P = ?1:V, ?1:V⟩ < G⟨?1:V, ?0:P⟩")
        self.assertEqual(match.render_skeleton(node, {}),
                         "F⟨?0:V = ?1:V, ?1:V⟩ < G⟨?1:V, ?0:V⟩")
        self.assertEqual(match.render_skeleton(node), "F⟨?0 = ?1, ?1⟩ < G⟨?1, ?0⟩")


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
