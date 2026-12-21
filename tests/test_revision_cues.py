import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from revision_cues import FLIP, encode, flip, rule, single


class CueTests(unittest.TestCase):
    def test_names_are_local_and_a_repeated_factor_cannot_select(self):
        seq = encode("Revert the route", {"distance": 3, "time": 2}, {"route": "distance"})
        self.assertEqual(seq, encode("Revert the price", {"price": 3, "stock": 2}))
        self.assertEqual(rule(seq), "a")
        self.assertEqual(rule(encode("Undo the doubling", {"price": 3, "stock": 2})), "b")
        self.assertIsNone(single(encode("Undo the doubling", {"price": 2, "stock": 2})))

    def test_consistent_and_conflicting_clauses(self):
        for text, result in (("Keep only the price change", "b"),
                             ("Keep the stock change and undo the price", "a"),
                             ("Undo price and stock", None), ("Undo one of them", None),
                             ("Keep the price change but undo price", None)):
            seq = encode(text, {"price": 3, "stock": 2})
            self.assertEqual(rule(seq), result, text)
            self.assertEqual(rule(flip(seq)), FLIP.get(result))

    @unittest.skipUnless(importlib.util.find_spec("torch"), "requires PyTorch")
    def test_training_cues_have_an_opposite_partner(self):
        from revision_model import ROLES, examples, nearest
        rows = examples()
        self.assertEqual(len(rows), 1552)
        for seq, label in rows.items():
            self.assertEqual(ROLES[rows[flip(seq)]], FLIP.get(ROLES[label]))
        seq = encode("I undo the stock tripling", {"price": 2, "stock": 3})
        self.assertEqual(nearest(flip(seq), rows), FLIP.get(nearest(seq, rows)))
