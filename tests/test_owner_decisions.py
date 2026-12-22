"""Check typed reasoning and independent complete records without loading a model."""

from dataclasses import replace
import unittest

from experiments.owner_choice import audit
from experiments.owner_choice.episodes import cases
from experiments.owner_choice.policy import Entry, Query, decide, resolve
from experiments.owner_choice.records import History, record, supplied


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.q = Query("jar", "buttons")
        self.a = Entry("a", "jar", "buttons", 0, 1)
        self.b = Entry("b", "jar", "buttons", 6, 2)

    def test_zero_and_irrelevant_changes(self):
        extra = replace(self.b, item="stones", capacity=100, source=3)
        for pair in [(self.a, self.b), (self.b, self.a)]:
            split = decide(pair + (extra,), self.q)
            self.assertEqual(split.action, "ask")
            self.assertEqual(resolve(split, "a").action, 0)
            self.assertEqual(resolve(split, "b").action, 6)
            self.assertEqual(resolve(split, None).reason, "unrecognized reply")
            self.assertEqual(decide(pair, replace(self.q, owner="a")).action, 0)
            self.assertEqual(decide(pair, replace(self.q, owner="b")).action, 6)
            self.assertEqual(resolve(replace(split, readings=(self.a, self.a)), "a").kind,
                             "refuse")

    def test_missing_is_different_from_ambiguous(self):
        pair = self.a, replace(self.b, capacity=0)
        self.assertEqual(decide(pair, self.q).action, 0)
        unknown = tuple(replace(e, capacity=None) for e in pair)
        self.assertEqual(decide(unknown, self.q).action, "missing")
        self.assertEqual(decide((self.a, unknown[1]), self.q).reason, "one unknown")
        self.assertEqual(decide((self.a, self.b, replace(self.a, capacity=4)), self.q).reason,
                         "conflict")
        self.assertEqual(decide((self.a, self.b, replace(self.a, owner="x")), self.q).reason,
                         "third owner")
        self.assertEqual(decide((self.a, replace(self.b, capacity=True)), self.q).kind, "refuse")

    def test_branch_snapshots_do_not_mutate(self):
        split = decide((self.a, self.b), self.q)
        original = History(("first", "second"))
        pending = original.apply(split, "How many?", "Whose?")
        self.assertNotEqual(original.snapshot(), pending.snapshot())
        before = pending.snapshot()
        for owner in ("b", "a"):
            done = pending.apply(resolve(split, owner), owner, None)
            self.assertEqual(done, original)
            self.assertEqual(pending.snapshot(), before)
        self.assertEqual(pending.apply(resolve(split, None), "Neither.", None), pending)

    def test_reject_forged_split_before_question(self):
        case = next(c for c in cases("pilot") if c.state == 1 and c.variant == "regular")
        split = supplied(case)
        a, b = split.readings
        for bad in (replace(b, capacity=a.capacity), replace(b, item="different"),
                    replace(b, capacity=-1), replace(b, capacity=True)):
            history = History(case.lines)
            row, after = record(case, history, case.question, replace(split, readings=(a, bad)))
            self.assertEqual(row["refusal_reason"], "uncertified split")
            self.assertEqual(after, history)

    def test_population_and_corruptions(self):
        for name in audit.PINS:
            schedule = cases(name)
            self.assertEqual(len(schedule), 690)
            result = audit.check(name)
            self.assertEqual(result["records"], dict(original=420, changed=420, refusals=90))
            self.assertEqual(len(result["rejected"]), 17)
            self.assertNotIn("pairs", result["controls"]["changed"]["all"])
            self.assertEqual(result["controls"]["original"]["all"][
                "blind_decision_pairs_upper_bound"], 20)
            self.assertEqual(result["sha256"], audit.PINS[name])
