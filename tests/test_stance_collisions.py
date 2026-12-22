"""Controlled masking and supplied-memory checks for the one-word experiment."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch"), "optional stance diagnostic")
class StanceChecks(unittest.TestCase):
    def setUp(self):
        text = " the capacity of Nia's tulver is 7 beads."
        self.rows = [dict(act=act, positive="I confirm"+text, contrast="I "+w+text)
                     for act, w in (("deny", "deny"), ("uncertain", "doubt")) for _ in range(6)]

    def test_collisions_bound_exact_readings(self):
        from stance_collisions import representation
        info = representation(self.rows, {})
        self.assertEqual(info["identical_pairs"], 12)
        self.assertEqual(info["ceiling"], 12)
        self.assertEqual(info["raw_ceiling"], 24)
        info = representation(self.rows, {"confirm": 3, "deny": 4, "doubt": 5})
        self.assertEqual(info["identical_pairs"], 0)
        self.assertEqual(info["ceiling"], 24)

    def test_refuse_more_than_one_substitution(self):
        from stance_collisions import representation
        self.rows[0]["positive"] = "Yes, "+self.rows[0]["positive"]
        with self.assertRaises(ValueError):
            representation(self.rows, {})

    def test_supplied_turns_cover_all_memory_paths(self):
        from stance_collisions import evaluate, Provided, representation
        oracle = Provided()
        result = evaluate({}, oracle, oracle, self.rows, representation(self.rows, {}))
        self.assertEqual(result["counts"]["both"], 12)
        self.assertEqual(result["counts"]["empty_contrast_writes"], 0)
        self.assertEqual(result["counts"]["known_false_disputes"], 0)
