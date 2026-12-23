"""Synthetic checks of the posthoc operand audit without any trained weights."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


class Reports(unittest.TestCase):
    def test_original_replies_and_programs_are_preserved(self):
        def load(name):
            return json.loads((ROOT/"results"/f"turn_{name}.json").read_bytes())

        earlier, operands, crossed = map(load, ("width", "operands", "cross"))
        self.assertEqual(earlier["source"], operands["source"])
        self.assertEqual(operands["source"], crossed["source"])
        self.assertEqual(set(earlier["results"]), set(operands["methods"]))
        self.assertEqual(set(crossed["methods"]), {"turn", "inferred", "add"})
        for name, audit in operands["methods"].items():
            old = earlier["results"][name]
            self.assertEqual(audit["answers"], old["public"]["answers"])
            self.assertEqual(audit["total"]["stages"]["exact"], old["evidence"]["exact"])
            self.assertEqual(sum(audit["absent"].values()), audit["total"]["stages"]["no_memory_program"])
            for stats in [audit["total"], audit["multiple"], *audit["by_size"].values()]:
                for category in ("stages", "grades", "keys"):
                    self.assertEqual(sum(stats[category].values()), stats["items"])
                self.assertLessEqual(sum(stats["lucky"].values()), stats["grades"].get("c", 0))
        self.assertEqual(crossed["histories"], 1000 + 2*crossed["pairs"])
        for name, run in crossed["methods"].items():
            self.assertEqual(run["answers"], operands["methods"][name]["answers"])
            kept = sum(r["pairs"] for r in run["contrasts"].values())
            self.assertGreater(kept, 0)
            self.assertEqual(sum(run["excluded"].values()) + kept, crossed["pairs"])
            for kind, row in run["contrasts"].items():
                self.assertLessEqual(row["exact"], min(row["attempted"], row["originals"]))
                self.assertEqual(row["pairs"], crossed["methods"]["turn"]["contrasts"][kind]["pairs"])
                if name == "add":
                    self.assertEqual(row["exact"], 0)


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class TurnOperands(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import turn_operands
            import turn_cross
        cls.audit = turn_operands
        cls.cross = turn_cross

    def test_operation_and_unordered_operand_errors_are_separate(self):
        # Reversing a subtraction changes the answer without changing either address.
        key = (1, 1, 0)
        for other, expected in (((1, 1, 0), "exact"), ((1, 0, 1), "direction"),
                                ((3, 0, 1), "operation"), ((0, 0, 1), "operation"),
                                ((1, 1, 2), "operands"), ((1, 3, 2), "operands"),
                                ((2, 0, 2), "both"), ((3, 3, 2), "both")):
            with self.subTest(other=other):
                self.assertEqual(self.audit.relation(other, key), expected)
                self.assertEqual(self.audit.relation(key, other), expected)
        self.assertEqual(self.audit.relation((3, 0, 9), (3, 9, 0)), "direction")

    def test_invalid_programs_cannot_be_equal_or_count_as_contrasts(self):
        key = (1, 0, 1)
        for bad in ((0, 1, 0), (2, 1, 0), (1, 2, 2), (4, 0, 1), (1, -1, 0),
                    (1, 0, 10), (1, 0), (1, 0, 1, 2), (True, 0, 1), (1, False, 1)):
            for left, right in ((bad, key), (key, bad), (bad, bad)):
                with self.subTest(left=left, right=right), self.assertRaises(ValueError):
                    self.audit.relation(left, right)

    def test_each_changed_program_pair_contributes_even_when_unanswered(self):
        keys = [(1, 0, 1), (1, 1, 0), (1, 1, 2), (2, 0, 1)]
        guesses = [keys[0], keys[1], (1, 2, 1), None]
        expected = {
            "direction": dict(pairs=1, groups=1, attempted=1, exact=1),
            "operands": dict(pairs=2, groups=1, attempted=2, exact=0),
            "operation": dict(pairs=2, groups=1, attempted=0, exact=0),
            "both": dict(pairs=1, groups=1, attempted=0, exact=0),
        }
        self.assertEqual(self.audit.contrasts(["A"]*4, keys, guesses), expected)

    def test_exact_body_groups_keep_distinct_questions_and_exclude_unbound_keys(self):
        x, y = (0, 0, 1), (1, 0, 1)
        # Four x/y pairs in A, two attempted correctly. In B the guesses are swapped.
        bodies = ["A", "B", "A", "A", "A", "B", "A", "a", "A "]
        keys = [x, y, x, y, y, x, None, y, x]
        guesses = [x, x, x, None, y, y, x, y, x]
        expected = {"operation": dict(pairs=5, groups=2, attempted=3, exact=2)}
        self.assertEqual(self.audit.contrasts(bodies, keys, guesses), expected)
        self.assertEqual(self.audit.contrasts(bodies[::-1], keys[::-1], guesses[::-1]), expected)
        self.assertEqual(self.audit.contrasts(["A"]*3, [x, x, None], [x, y, y]), {})

    def test_empty_and_misaligned_inputs(self):
        self.assertEqual(self.audit.contrasts([], [], []), {})
        for count in range(3):
            args = [["A"], [(0, 0, 1)], [None]]
            args[count] = []
            with self.subTest(short=count), self.assertRaises(ValueError):
                self.audit.contrasts(*args)

    def test_repair_counts_exclude_lucky_and_missing_answers(self):
        key = (0, 0, 1)
        rows = [(3, "source", key, actual, mark) for actual, mark in
                ((key, "c"), ((0, 1, 2), "c"), ((0, 0, 2), "w"),
                 ((1, 1, 0), "w"), ((2, 0, 2), "w"), (None, "u"))]
        counts = self.audit.counts(rows)
        self.assertEqual(counts["repair_operands"], 1)
        self.assertEqual(counts["repair_operation"], 1)
        self.assertEqual(counts["lucky"], {"operands": 1})
        self.assertEqual(counts["matched_pairs"], dict(executed=5, first=5, last=0, reader=2))
        with self.assertRaises(ValueError):
            self.audit.counts([(3, "source", key, key, "w")])

    def test_cross_schedule_keeps_diagonal_and_excludes_numeric_requests(self):
        pairs = [["A 3 B 5.", "Both?"], ["A 5 B 1.", "Difference?"],
                 ["A 3 B 1.", "What about 4?"], ["A 2 B 1.", "Plus a dozen?"],
                 ["A 5 C 3.", "Which?"]]
        cases, order = self.cross.schedule(pairs)
        self.assertEqual(cases, [(0, 1)])
        self.assertEqual(order, [(i, i) for i in range(5)] + [(0, 1), (1, 0)])

    def test_both_calculations_must_work_on_both_histories(self):
        check = self.cross.exclusion
        x, y = (0, 0, 1), (1, 0, 1)
        values = ((8, 4), (5, 2))
        self.assertIsNone(check((x, y), values))
        self.assertEqual(check((x, None), values), "uncertified")
        self.assertEqual(check((x, x), values), "same key")
        self.assertEqual(check((x, (3, 0, 1)), values), "invalid")
        self.assertEqual(check((x, (1, 1, 0)), values), "invalid")
        self.assertEqual(check((x, y), ((8, 4), (5, 0))), "tied")
        self.assertEqual(check((x, (1, 2, 1)), values), "question operand")

    def test_two_correct_diagonals_do_not_establish_a_request_effect(self):
        x, y = (0, 0, 1), (0, 0, 2)
        check = self.cross.check
        self.assertEqual(check((x, y), (x, x, y, y)),
                         dict(attempted=True, originals=True, exact=False, invariant=True))
        self.assertEqual(check((x, y), (x, y, x, y)),
                         dict(attempted=True, originals=True, exact=True, invariant=False))
        self.assertEqual(check((x, y), (None, None, x, y)),
                         dict(attempted=False, originals=False, exact=False, invariant=False))
