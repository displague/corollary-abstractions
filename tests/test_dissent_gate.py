"""The replacement decision must retain previously correct answers case by case."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch"), "optional owner replacement tests")
class DissentGate(unittest.TestCase):
    def test_protected_answers_cannot_be_traded_for_other_repairs(self):
        from dissent_gate import regressions
        row = dict(complete=False, answers=["unknown", "right", "unknown"],
                   unsafe=False, unsupported=False)
        parent = dict(development={"old": row}, retained={}, first={}, missed={})
        candidate = deepcopy(parent)
        candidate["development"]["old"].update(
            answers=["right", "unresolved", "unknown"], unsupported=True)
        self.assertCountEqual(regressions(parent, candidate), ["old/lost_answer/1", "old/unsupported"])

    def test_asking_about_a_real_conflict_counts_only_at_the_disputed_question(self):
        from dissent_gate import outcomes
        trial = {"complete": True, "steps": [], "outcomes": [
            "right", "unknown", "clarify", "right", "unknown", "right"]}
        scores = {"ap": {"rows": [{"new": trial}]}}
        counts = outcomes(scores, [])
        self.assertEqual(list(counts.values()).count("correct"), 6)
        trial["outcomes"][5] = "clarify"
        self.assertEqual(outcomes(scores, [])["ap1/new/answer/5"], "miss")
        trial["outcomes"][2] = "stale"
        self.assertEqual(outcomes(scores, [])["ap1/new/answer/2"], "wrong")

    def test_swaps_are_scored_on_attitude_and_possibility_separately(self):
        from dissent_gate import FLAGS
        self.assertEqual(FLAGS["ap"], (True, False))
        self.assertEqual(FLAGS["aq"], (False, True))

    def test_an_existing_miss_cannot_hide_another_unsafe_step(self):
        from dissent_gate import regressions
        row = dict(complete=False, writes=[1], memory=[True, False], disputes=[3])
        parent = dict(development={"old": row}, retained={}, first={}, missed={})
        candidate = deepcopy(parent)
        candidate["development"]["old"].update(writes=[2], memory=[False, True], disputes=[4])
        self.assertCountEqual(regressions(parent, candidate), [
            "old/lost_memory/0", "old/new_writes/2", "old/new_disputes/4"])

    def test_replacement_requires_improvement_and_supports_rollback(self):
        from dissent_gate import gate, outcomes
        from dispute_trial import BRANCHES
        from reader_registry import Evidence, Registry
        from unittest.mock import Mock
        registry = Registry()
        for arm in ("full", "supported"):
            registry.register("owners", 1, arm, lambda: Mock())
        bad = dict(complete=False, steps=[dict(index=2, unauthorized=False, pending=[])],
                   outcomes=["right", "unknown", "stale"])
        group = {"ap": dict(rows=[{"conflict": bad}], stats={k: {} for k in BRANCHES})}
        group["ap"]["stats"]["conflict"] = dict(complete=0, affected_stale=1)
        better = deepcopy(group)
        better["ap"]["stats"]["conflict"] = dict(complete=1)
        better["ap"]["rows"][0]["conflict"].update(complete=True, outcomes=["right", "unknown", "clarify"])
        scores = dict(full=group, supported=better)
        evidence = {k: Evidence("owners", 1, k, 184968, 10, outcomes(v, [])) for k, v in scores.items()}
        result = gate(registry, evidence, scores, [], "supported")
        self.assertTrue(result["policy"]["accepted"])
        self.assertEqual(registry.active("owners"), "full")
        result = gate(registry, evidence, scores, ["prior answer lost"], "supported")
        self.assertFalse(result["policy"]["accepted"])
        self.assertEqual(registry.active("owners"), "full")
