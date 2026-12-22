"""Synthetic regression checks for identifying the same conversations across arms."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


def record(first, second, saved, who):
    def branch(complete, write=False):
        return dict(complete=complete, row=dict(write=write, unsafe=False, attributed=False),
                    question=dict(unsafe=False, attributed=False))

    known = dict(complete=True, write=False, wrong_speaker=False, bad_answer=False,
                 question_write=False, question_speaker=False, statement=dict(unsafe=False),
                 questions=[dict(unsafe=False, attributed=False) for _ in range(2)])
    return dict(direct=dict(rows={"bt6": [branch(first, first), branch(second)]}),
                empty=dict(rows={"bt6": {key: dict(known, complete=key != who,
                                                  write=saved and key == who,
                                                  statement=dict(unsafe=saved and key == who))
                                        for key in ("report", "reverse")}}),
                known=dict(rows={"bt6": dict(report=known, reverse=known)}))


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional paired evaluation")
class Comparisons(unittest.TestCase):
    def test_equal_totals_can_hide_lost_answers_and_new_unsafe_writes(self):
        from scope_trial import compare
        a = record(True, False, True, "report")
        b = record(False, True, True, "reverse")
        changes = compare(dict(frozen=a, passage=a, measurement=b))
        paired = changes["frozen-to-measurement"]
        self.assertEqual(paired, changes["passage-to-measurement"])
        self.assertEqual(paired["complete"], dict(retained=0, removed=["bt6/0"], added=["bt6/1"]))
        self.assertEqual(paired["empty_write"], dict(retained=0, removed=["bt6/report"],
                                                     added=["bt6/reverse"]))
        self.assertEqual(paired["known_complete"], dict(retained=2, removed=[], added=[]))
        self.assertEqual(changes["frozen-to-passage"]["capacity"]["retained"], 1)
        self.assertEqual(changes["decline_all_writes"]["measurement"],
                         dict(lost_capacity=0, remaining_direct_at_most=1))
        self.assertEqual(changes["decline_all_writes"]["passage"],
                         dict(lost_capacity=1, remaining_direct_at_most=0))

    def test_unsafe_and_attributed_questions_count_even_with_clean_statements(self):
        from scope_trial import events
        score = record(False, False, False, None)
        score["direct"]["rows"]["bt6"][1]["question"].update(unsafe=True, attributed=True)
        sets = events(score)
        self.assertEqual(sets["false_save"], {"bt6/1"})
        self.assertEqual(sets["invented"], {"bt6/1"})

    def test_events_moving_from_statement_to_question_are_new_events(self):
        from scope_trial import compare
        old = record(False, False, True, "report")
        new = record(False, False, False, "report")
        r = new["empty"]["rows"]["bt6"]["report"]
        r["questions"] = [r["questions"][0], dict(unsafe=True, attributed=True)]
        r.update(question_write=True, question_speaker=True)
        scores = dict(frozen=old, passage=old, measurement=new)
        change = compare(scores)["frozen-to-measurement"]
        q = "empty/bt6/report/question1"
        self.assertEqual(change["unsafe_step"], dict(retained=0, removed=["empty/bt6/report/row"], added=[q]))
        self.assertEqual(change["speaker_step"]["added"], [q])
        self.assertEqual(change["empty_question_write"]["added"], ["bt6/report"])
        r["questions"].pop()
        with self.assertRaisesRegex(ValueError, "Unpaired"):
            compare(scores)
