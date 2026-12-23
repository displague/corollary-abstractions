"""Historical results and independent checks without weights or external services."""
import ctypes
import json
from pathlib import Path
import unittest

from experiments.owner_replay import endorsement, endorsement_trial as trial, stance_native, support
from experiments.owner_replay.support_repeat import Together


class Endorsement(unittest.TestCase):
    def test_pairs_keep_amounts_and_change_support(self):
        self.assertEqual(trial.check("endorsement"),
                         dict(at_most_eight=13, pairs=24, same=0, shorter=21, ties=2))
        self.assertEqual(trial.check("balanced"),
                         dict(at_most_eight=0, pairs=24, same=0, shorter=0, ties=24))
        for name in trial.PINS:
            self.assertEqual(trial.classify(lambda _: True, name)["total"]["pairs"], 0)

    def test_mutations_do_not_keep_credit(self):
        row = trial.stories("balanced")[0]
        key = trial.keys("balanced")[0]
        with self.assertRaises(ValueError):
            trial.histories(dict(row, alternate="The beans are gone."))
        with self.assertRaises(ValueError):
            trial.direct_side(row, dict(key, b=key["a"]))
        with self.assertRaises(ValueError):
            trial.histories(dict(row, index=-1))

    def test_matched_but_excluded_and_unknown_are_different(self):
        terms = frozenset(("ari", "beads"))
        a = support.Statement("first", terms, "now", 12)
        b = support.Statement("second", terms, "now", 25)
        q = support.Statement("ask", terms, "now", None)

        def decide(f):
            return support.decide((a, b), q, Together(), endorsed=f)

        self.assertIsNone(decide(lambda t: True if t == a.text else None))
        self.assertIsNone(decide(lambda _: 1))
        self.assertEqual(decide(None).kind, "conflict")
        self.assertEqual(support.render(q, decide(lambda _: False)).action, "missing")
        ans = support.render(q, decide(lambda t: t == a.text))
        self.assertEqual((ans.action, ans.sources), (12, ("first",)))

        class Partial:
            def batch(self, lines):
                return [True]

        with self.assertRaises(ValueError):
            decide(Partial())

    def test_stance_does_not_turn_an_unknown_into_a_denial(self):
        self.assertIsNone(endorsement.direct(None))
        self.assertIsNone(endorsement.direct(("ask", "individual", "direct")))
        self.assertIs(endorsement.direct(("assert", "individual", "attributed")), False)
        self.assertIs(endorsement.direct(("assert", "individual", "direct")), True)
        self.assertIsNone(endorsement.majority([True, None, False]))
        self.assertIs(endorsement.majority([True, True, None]), True)
        self.assertIs(endorsement.majority([None, False, False]), False)

    def test_native_guard_and_layout(self):
        self.assertEqual(ctypes.sizeof(stance_native.Input), 160)
        self.assertEqual(ctypes.sizeof(stance_native.Scores), 80)
        self.assertEqual(ctypes.sizeof(stance_native.Weights), 246624)
        for top in (0., 1e-4, float("nan"), float("inf")):
            self.assertIsNone(stance_native.confident([top]+[0.]*18))
        self.assertEqual(stance_native.confident([0.]*18+[1.]), 18)
        for value in (65538, -1, 593, True):
            with self.assertRaises(ValueError):
                stance_native.inputs(([value]*40, [0]*40, [0]*40))
        with self.assertRaises(ValueError):
            stance_native.inputs(([2]*40, [0]*40, [256]*40))

    def test_retained_denominators(self):
        results = Path(__file__).resolve().parents[1]/"experiments"/"results"
        for cohort in trial.PINS:
            table = json.loads((results/f"{cohort}_trial.json").read_bytes())
            for method in [*table["chat"]["methods"].values(), table["reference"]]:
                scores = method["fresh"]
                total = scores["total"]
                self.assertEqual(total["correct"]+total["wrong"]+total["abstained"], 48)
                self.assertEqual(total["pairs"], sum(g["pairs"] for g in scores["groups"]))
                self.assertEqual(total["correct"], scores["codes"].count("+"))
                self.assertLessEqual(total["sourced_pairs"], total["pairs"])
        cost = json.loads((results/"stance_runtime.json").read_bytes())
        self.assertEqual(cost["conversations"], 96)
        self.assertEqual(cost["scripts"], 16)
        self.assertGreater(cost["checks"]["eligible"], 0)
        self.assertLess(cost["checks"]["max_abs"], stance_native.TOLERANCE)
