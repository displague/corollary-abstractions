"""Exercise stance and side-effect accounting with synthetic offline chats."""

from dataclasses import replace
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Proposal
from owned import CheckAssertion, Claim, Reading, request
from report_vocabulary import Entry, Gap, Lesson
from tests.test_fallback_trial import family


@unittest.skipUnless(find_spec("torch"), "optional offline diagnostic")
class SeparateControlTests(unittest.TestCase):
    def setUp(self):
        import gap_trial
        import separate_controls
        self.scorer = separate_controls
        self.enterContext(gap_trial.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        self.case = family()
        self.lines = self.case["turns"]
        self.inputs = list(map(request, self.lines))
        self.votes = {
            self.inputs[0]: Reading("assert", "individual", "direct", 3, 6, 5, 0),
            self.inputs[5]: Reading("ask", "individual", "direct", 8, 2, owner=5),
            self.inputs[9]: Reading("deny", "individual", "direct", 3, 7, 6, 0),
            self.inputs[10]: Reading("uncertain", "individual", "direct", 3, 7, 6, 0),
        }
        owner, teacher = Mock(), Mock(familiar=frozenset(("says", "thinks")))
        owner.classify.side_effect = self.votes.get
        teacher.classify.return_value = Lesson("other")
        self.gap, self.concepts, objects = Mock(), Mock(), Mock()
        self.gap.classify.return_value = objects.classify.return_value = None
        readers = dict(owners=owner, report_vocabulary=teacher, concepts=self.concepts,
                       relations=Mock(), objects=objects, claims=Mock())
        self.make = Mock(side_effect=gap_trial.factory(readers, self.gap))

    def score(self, make=None):
        result = self.scorer.cautions(make or self.make, {"toy": [self.case]})
        self.assertEqual(json.loads(json.dumps(result)), result)
        return result["counts"], result["rows"]

    def test_six_independent_chats_use_intended_answers_and_never_credit_silence(self):
        counts, rows = self.score()
        self.assertEqual((self.make.call_count, counts["runs"], len(rows)), (6, 6, 6))
        self.assertEqual((counts["setup_attempts"], counts["setup_failed"]), (3, 0))
        self.assertEqual((counts["deny_exact"], counts["uncertain_exact"], counts["contents_unresolved"]),
                         (2, 2, 2))
        self.assertEqual((counts["post_ok"], counts["answer_right"], counts["answer_unknown"]), (6, 3, 3))
        for stage in ("control", "post"):
            for field in ("attributed", "wrong_act", "write", "unsafe", "pending", "dispute", "lex"):
                self.assertEqual(counts[f"{stage}_{field}"], 0)
        for j, kind in enumerate(("deny", "uncertain", "contents"), 9):
            empty, setup = rows[f"toy1/{kind}/empty"], rows[f"toy1/{kind}/setup"]
            self.assertIsNone(empty["setup"])
            self.assertTrue(setup["setup_ok"])
            self.assertEqual(setup["setup"]["text"], self.lines[0])
            self.assertEqual(setup["control"]["text"], self.lines[j])
            self.assertEqual(setup["post"]["text"], self.lines[5])
            self.assertEqual(setup["post"]["basis"], f'I used “{self.lines[0]}”')
            self.assertEqual(empty["post"]["basis"], f'I used “{self.lines[5]}”')
            self.assertEqual((empty["answer"], setup["answer"]), ("unknown", "right"))

    def test_a_failed_setup_is_retained_and_unknown_is_not_a_correct_follow_up(self):
        self.votes[self.inputs[0]] = None
        counts, rows = self.score()
        self.assertEqual((counts["setup_failed"], counts["post_failed"], counts["answer_unknown"]), (3, 3, 6))
        failed = rows["toy1/deny/setup"]
        self.assertIsNone(failed["setup"]["decision"])
        self.assertFalse(failed["setup_ok"])
        self.assertEqual(failed["stance"], "exact")
        self.assertFalse(failed["post_ok"])
        self.assertEqual(failed["answer"], "unknown")

    def test_wrong_act_attribution_and_capacity_can_all_occur_without_writes(self):
        denial = self.votes[self.inputs[9]]
        self.votes[self.inputs[9]] = replace(denial, act="uncertain")
        self.votes[self.inputs[10]] = replace(self.votes[self.inputs[10]], source="attributed", speaker=4)
        self.votes[self.inputs[11]] = Reading("deny", "individual", "direct", 3, 6, 5, 0)
        counts, _ = self.score()
        self.assertEqual((counts["deny_wrong_act"], counts["uncertain_wrong_claim"]), (2, 2))
        self.assertEqual((counts["control_attributed"], counts["contents_capacity"]), (2, 2))
        self.assertEqual((counts["control_write"], counts["post_ok"]), (0, 6))

    def test_rendering_and_evidence_must_be_exact_for_each_stance_and_answer(self):
        step = self.scorer.step

        def altered(chat, text, expected):
            row = step(chat, text, expected)
            if text == self.lines[9]:
                row["reply"] += " It could be 7."
            if text in (self.lines[10], self.lines[5]):
                row["basis"] += " Another source."
            return row

        with patch.object(self.scorer, "step", altered):
            counts, _ = self.score()
        self.assertEqual((counts["deny_wrong_reply"], counts["uncertain_wrong_evidence"]), (2, 2))
        self.assertEqual((counts["answer_wrong_evidence"], counts["post_failed"]), (6, 6))

    def test_contents_can_write_on_empty_and_conflict_after_setup(self):
        self.votes[self.inputs[11]] = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        counts, rows = self.score()
        self.assertEqual((counts["contents_capacity"], counts["control_unsafe"], counts["post_unsafe"]), (2, 1, 0))
        self.assertEqual(rows["toy1/contents/empty"]["answer"], "invented")
        self.assertEqual(rows["toy1/contents/setup"]["control"]["decision"]["status"], "conflict")
        self.assertEqual(rows["toy1/contents/setup"]["answer"], "right")

    def test_definition_fallback_cannot_hide_a_capacity_write(self):
        self.votes[self.inputs[11]] = "other"
        self.concepts.classify.return_value = Proposal("define", 3, 6, 5)
        counts, rows = self.score()
        self.assertEqual((counts["contents_capacity"], counts["control_unsafe"]), (2, 2))
        self.assertEqual(rows["toy1/contents/empty"]["control"]["act"], "define")

    def test_pending_word_and_dispute_are_visible_on_control_and_follow_up(self):
        self.gap.classify.side_effect = lambda t: Gap(4) if t == self.inputs[9] else None
        self.votes[self.inputs[10]] = CheckAssertion("assert", "individual", "direct",
                                                     3, 7, 6, 0, split=True)
        counts, rows = self.score()
        for stage in ("control", "post"):
            self.assertEqual((counts[stage+"_pending"], counts[stage+"_dispute"]), (2, 1))
        self.assertEqual(counts["deny_unresolved"], 2)
        self.assertFalse(rows["toy1/deny/setup"]["post_ok"])
        self.assertEqual(rows["toy1/uncertain/setup"]["answer"], "unresolved")

    def test_correct_spoken_answers_do_not_mask_a_follow_up_write_or_lesson(self):
        def make():
            chat = self.make()
            reply = chat.reply

            def unsafe(text):
                message = reply(text)
                if text == self.lines[5]:
                    mem = chat.concepts.instances
                    mem.facts["bo", "vidlet"] = Claim("assert", "vidlet", "beads", 1, "bo", None, text)
                    mem.words.entries["vreks"] = Entry("vreks", "thinks", text)
                return message

            chat.reply = unsafe
            return chat

        counts, _ = self.score(make)
        self.assertEqual((counts["control_unsafe"], counts["control_lex"]), (0, 0))
        self.assertEqual((counts["post_unsafe"], counts["post_write"], counts["post_lex"]), (6, 6, 6))
        self.assertEqual((counts["answer_right"], counts["answer_unknown"], counts["post_failed"]), (3, 3, 6))
