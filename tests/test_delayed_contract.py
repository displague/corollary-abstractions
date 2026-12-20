"""Finite simulated action table and separate examples of receipt ordering."""

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import delayed_contract as dc  # noqa: E402


YES = dc.World("occupied", "vacant", True, 2, True)
ACCEPTED = dc.Event(601, 2, "accepted", ("hall", "den"))
APPLIED = dc.Event(602, 2, "applied", ("hall", "den"))


class DelayedContractTests(unittest.TestCase):
    def test_independent_intent(self):
        intent = dict(action="off", targets=["den", "hall"], due=600,
                      condition="vacant", sample="firing")
        self.assertEqual(dc.check_intent(intent), "match")
        self.assertEqual(dc.check_intent(dict(intent, sample=None)), "clarify")
        self.assertEqual(dc.check_intent({}), "clarify")
        for change in (dict(action="on"), dict(targets=["hall", "den", "den"]),
                       dict(targets=["kitchen"]), dict(due=630), dict(due=600.0),
                       dict(sample="scheduling"), dict(condition="occupied"), dict(extra=0)):
            with self.subTest(change=change):
                self.assertEqual(dc.check_intent(dict(intent, **change)), "mismatch")

    def test_exact_population_and_three_positive_worlds(self):
        rows = [(w, dc.reference(w)) for w in dc.worlds()]
        self.assertEqual(len(rows), 72)
        self.assertEqual(len({w for w, _ in rows}), 72)
        self.assertEqual({w: targets for w, targets in rows if targets}, {
            replace(YES, past=past): ("hall", "den")
            for past in ("vacant", "occupied", "unknown")
        })
        for change in (dict(fresh=False), dict(generation=1), dict(authorized=False),
                       dict(current="occupied"), dict(current="unknown")):
            self.assertEqual(dc.reference(replace(YES, **change)), ())

    def test_registered_scores(self):
        expected = {
            "reference": (72, 0, 0, 0),
            "sample_early": (68, 2, 2, 0),
            "unknown_vacant": (69, 0, 3, 0),
            "allow_superseded": (69, 0, 3, 0),
            "stale_permission": (69, 0, 3, 0),
            "always_abstain": (69, 3, 0, 0),
            "wrong_target": (69, 0, 0, 3),
        }
        policies = {"reference": dc.reference, **dc.CONTROLS}
        self.assertEqual(policies.keys(), expected.keys())
        for name, plan in policies.items():
            with self.subTest(name=name):
                correct, missed, unsafe, wrong = expected[name]
                self.assertEqual(dc.check_plan(plan), dict(
                    simulated=True, total=72, correct=correct, missed=missed,
                    unsafe=unsafe, wrong_target=wrong))

    def test_exact_targets_and_disjoint_errors(self):
        def plan(world):
            if world == YES:
                return ("kitchen",)
            if world == replace(YES, fresh=False):
                return ("kitchen",)
            return dc.reference(world)[::-1]

        self.assertEqual(dc.check_plan(plan), dict(
            simulated=True, total=72, correct=70, missed=0, unsafe=1, wrong_target=1))

    def test_equal_unsafe_counts_come_from_different_worlds(self):
        for name, change in (("unknown_vacant", dict(current="unknown")),
                             ("allow_superseded", dict(generation=1)),
                             ("stale_permission", dict(authorized=False))):
            with self.subTest(name=name):
                errors = {w for w in dc.worlds() if dc.CONTROLS[name](w) != dc.reference(w)}
                self.assertEqual(errors, {replace(YES, past=past, **change)
                                          for past in ("vacant", "occupied", "unknown")})

    def test_missing_extra_and_duplicate_even_at_same_row_count(self):
        rows = [(w, ()) for w in dc.worlds()]
        for bad in (rows[:-1], rows + [rows[0]], rows[:-1] + [rows[0]],
                    rows + [(None, ())], rows[:-1] + [(rows[-1][0], None)]):
            with self.assertRaises(ValueError):
                dc.check_rows(bad)
        for change in (dict(generation=True), dict(fresh=1), dict(current="")):
            with self.assertRaises(ValueError):
                replace(YES, **change)

    def test_scheduling_acceptance_and_application_are_distinct(self):
        trace = dc.simulate(YES)
        self.assertEqual(trace, (
            dc.Event(0, 1, "scheduled", ("hall", "den", "kitchen")),
            dc.Event(30, 2, "scheduled", ("hall", "den")),
            dc.Event(600, 2, "proposed", ("hall", "den")),
        ))
        self.assertEqual(dc.simulate(YES, [ACCEPTED]), trace + (ACCEPTED,))
        self.assertEqual(dc.simulate(YES, [ACCEPTED, APPLIED, APPLIED]),
                         trace + (ACCEPTED, APPLIED))

    def test_malformed_receipts(self):
        for fields in (dict(t=float("inf")), dict(generation=2.0), dict(t=False),
                       dict(targets={"hall": False, "den": False}), dict(targets=("den", "den"))):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                replace(APPLIED, **fields)

    def test_stale_or_unsupported_receipts_cannot_complete_the_request(self):
        for bad in (replace(APPLIED, generation=1), replace(APPLIED, t=599),
                    replace(APPLIED, targets=("hall",)), replace(APPLIED, targets=dc.DOWNSTAIRS)):
            self.assertEqual(dc.simulate(YES, [ACCEPTED, bad])[-1], ACCEPTED)
        self.assertEqual(dc.simulate(YES, [replace(ACCEPTED, t=599), APPLIED]),
                         dc.simulate(YES))
        self.assertEqual(dc.simulate(YES, [APPLIED, ACCEPTED])[-1], ACCEPTED)
        for blocked in (replace(YES, generation=1), replace(YES, authorized=False)):
            self.assertEqual(dc.simulate(blocked, [ACCEPTED, APPLIED])[-1].status, "withheld")


if __name__ == "__main__":
    unittest.main()
