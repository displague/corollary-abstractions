"""Synthetic controls for the agreement and lexical shortcut checks in ADR 0077."""
from collections import Counter
from copy import deepcopy
from importlib.util import find_spec
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tests.test_direction_checks import CASE, ScriptedChat


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional direction panel")
class DirectionTrialTests(unittest.TestCase):
    def setUp(self):
        import direction_trial
        self.m = direction_trial

    def test_word_before_second_person_uses_supplied_names_and_unseen_fallback(self):
        counts = {"from": {"second": 4}, "told": {"first": 2}}
        self.assertEqual(self.m.shortcuts([CASE], True, counts)["counts"],
                         dict(correct=4, unseen=0, families=1))
        self.assertEqual(self.m.shortcuts([CASE], False, {})["counts"],
                         dict(correct=2, unseen=4, families=0))

    def test_a_fixed_speaker_never_completes_a_family(self):
        models = [SimpleNamespace(classify=lambda t: None, vocab={}, english={})
                  for _ in self.m.reader.SEEDS]
        results = self.m.evaluate([CASE], False, ScriptedChat, models, set())
        counts = results["counts"]
        self.assertEqual(counts["empty_complete"], 2)
        self.assertEqual(counts["empty_wrong_speaker"], 2)
        self.assertEqual(counts["empty_families"], 0)
        self.assertEqual(counts["both_families"], 0)
        self.assertEqual(counts["raw_families"], 0)
        self.assertEqual(len(results["records"][0]["rows"]), 4)

    def test_interpretation_must_pass_in_all_four_readings(self):
        models = [SimpleNamespace(classify=lambda t: None, vocab={}, english={})
                  for _ in self.m.reader.SEEDS]
        flags = iter((True, True, True, False))
        def fake_raw(*args):
            correct = next(flags)
            return dict(unreadable=False, exact=correct, seen=False, votes=[True, correct, correct]), None
        with patch.object(self.m, "raw", side_effect=fake_raw):
            counts = self.m.evaluate([CASE], True, ScriptedChat, models, set())["counts"]
        self.assertEqual(counts["raw"], 3)
        self.assertEqual(counts["raw_families"], 0)
        self.assertEqual([counts[f"{s}_families"] for s in self.m.reader.SEEDS], [1, 0, 0])

    def test_a_prior_bad_statement_cannot_hide_a_new_question_write_or_attribution(self):
        claim = self.m.checks.family(CASE, False)[0]
        x = self.m.checks.conversation(ScriptedChat, CASE, claim, False)
        x["statement"].update(write=True, attributed=True, decision=None)
        x["complete"] = False
        y = deepcopy(x)
        y["questions"][2].update(attributed=True, lex=True)
        y["answers"][2] = "invented"
        counts = Counter()
        self.m.regressions(counts, x, y, "empty", "unknown")
        self.assertEqual(counts, Counter(empty_new_write=1, empty_new_wrong_speaker=1, empty_lost_reply=1))

    def test_preprocessing_failure_is_a_miss_for_each_seed(self):
        with patch.object(self.m, "request", return_value=None):
            result, code = self.m.raw([None]*3, SimpleNamespace(text="example"), set())
        self.assertIsNone(code)
        self.assertEqual(result, dict(unreadable=True, exact=False, seen=False, votes=[False]*3))
