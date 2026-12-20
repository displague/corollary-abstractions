"""The fast novelty control must select the exact original payload."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import analogy_cost as cost
import corpus_analogy_split as cas


class NearestAuthoredTests(unittest.TestCase):
    def test_exhaustive_minimum(self):
        self.assertEqual(cost.controls(), 7 ** 4)

    def test_first_exact_payload_without_any_distance(self):
        def reject(*_):
            self.fail("exact match invoked edit distance")
        first, second = object(), object()
        pairs = [("x", None), ("found", first), ("found", second)]
        self.assertIs(cost.nearest("found", pairs, reject)[1], first)
        self.assertIs(cost.nearest("found", pairs[::-1], reject)[1], second)

    def test_length_bound_keeps_ties_and_skips_impossible_winners(self):
        seen = []

        def count(a, b):
            seen.append(b)
            return cas._edit(a, b)
        pairs = [("ac", 1), ("a", 2), ("much longer", 3)]
        self.assertEqual(cost.nearest("ab", pairs, count), ("a", 2))
        self.assertEqual(seen, ["ac", "a"])
        with self.assertRaises(ValueError):
            cost.nearest("ab", [])

    def test_registry_reads_only_c_and_the_present_pool(self):
        control = cas.BLIND_CONTROLS["nearest_authored_template"]
        self.assertIs(control, cas.ctl_nearest_authored)
        for text in ("x", "aa", "ac", "zzz", "α"):
            query = SimpleNamespace(c_tree=("slot", text))
            for pairs in ([("x", 0), ("aa", 1), ("x", 2)], [("ac", 3), ("α", 4)]):
                ctx = {"authored_pairs": pairs}
                self.assertEqual(control(query, ctx), cost.exhaustive_control(query, ctx))
