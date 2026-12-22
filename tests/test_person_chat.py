"""Score synthetic, offline speaker dialogues with and without a saved owner."""

from dataclasses import replace
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Reading, ReportReading, Speaker, request
from report_vocabulary import Lesson


LESSON = "Vreks means says."


def example(possible=False):
    aux = "might" if possible else "can"
    turns = ["Amy's vidlet holds 5 beads.", "Bo's vidlet holds 8 beads.",
             "Cal's vidlet holds 9 beads.", f"Bo says Amy's vidlet {aux} hold 7 beads near Cal.",
             f"Amy thinks Bo's vidlet {aux} hold 7 beads near Cal.",
             "How many beads fit in Amy's vidlet?", "How many beads fit in Bo's vidlet?",
             "How many beads fit in Cal's vidlet?", "How many beads fit in a vidlet?",
             "Amy's vidlet cannot hold 7 beads.", "Amy's vidlet might hold 7 beads.",
             "Amy's vidlet contains 7 beads."]
    return dict(people=["Amy", "Bo", "Cal"], name="vidlet", unit="beads", word="vreks",
                adverb="quietly", limits=[5, 8, 9, 7], turns=turns)


@unittest.skipUnless(find_spec("torch"), "optional speaker chat scoring")
class PersonChatTests(unittest.TestCase):
    def setUp(self):
        import gap_trial
        import person_chat
        self.trial = person_chat
        self.enterContext(gap_trial.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        self.case = example()
        self.votes, self.speakers = {}, {}
        for j, text in enumerate(self.case["turns"]):
            if j < 3:
                self.votes[request(text)] = Reading("assert", "individual", "direct", 3, 6, 5, 0)
            elif 5 <= j < 8:
                self.votes[request(text)] = Reading("ask", "individual", "direct", 8, 2, owner=5)
            elif j == 8:
                self.votes[request(text)] = Reading("ask", "class", "direct", 6, 2)
        for possible, tentative, first in product((False, True), repeat=3):
            line = example(possible)["turns"][4 if tentative else 3].lower()
            words = line.split()
            words.insert(int(first), "quietly")
            turn = request(" ".join(words))
            act = "uncertain" if possible or tentative else "assert"
            # The owner reader always picks the incidental person. Only the pointer fixes it.
            self.votes[turn] = ReportReading(act, "individual", "attributed", 6, 10, 9, 3, 12,
                                             tentative=tentative, possible=possible)
            self.speakers[turn] = Speaker(0 if first else 1)
        owner, self.pointer = Mock(), Mock()
        teacher = Mock(familiar=frozenset(("says", "thinks")))
        owner.classify.side_effect = self.votes.get
        self.pointer.classify.side_effect = lambda x: self.speakers.get(x.turn)
        teacher.classify.side_effect = lambda t: (Lesson("teach", 0, 2) if t == request(LESSON)
                                                   else Lesson("other"))
        prior = dict(concepts=Mock(), objects=Mock(), relations=Mock(), claims=Mock(),
                     owners=owner, report_vocabulary=teacher, speaker=self.pointer)
        self.make = gap_trial.factory(prior, None)

    def dialogue(self, *, possible=False, reverse=False, taught=False, omit=False):
        return self.trial.dialogue(self.make, example(possible), 6 if possible else 0, reverse=reverse,
                                   taught=taught, omit=omit, times=[], keep=True)

    def test_both_orders_stances_and_alias_have_exact_visible_answers_and_sources(self):
        for possible, reverse, taught in product((False, True), repeat=3):
            with self.subTest(possible=possible, reverse=reverse, taught=taught):
                path = self.dialogue(possible=possible, reverse=reverse, taught=taught)
                self.assertTrue(path["complete"])
                self.assertTrue(path["stable"])
                self.assertEqual(path["answers"], ["right", "right", "right", "unknown"])
                self.assertEqual(path["people"], ["bo", "amy"])
                rows = path["rows"]
                self.assertEqual("teach" in rows, taught)
                self.assertEqual(rows["why"]["reply"], rows["first"]["basis"])
                for j, key in enumerate(("first", "reverse")):
                    row = rows[key]
                    d = row["decision"]
                    self.assertEqual((d["tentative"], d["possible"]), (bool(j), possible))
                    speaker, owner = ("Amy", "Bo") if j else ("Bo", "Amy")
                    self.assertEqual(d["claim"]["owner"], owner.lower())
                    verb = "thinks" if j else ("vreks" if taught else "says")
                    prefix = [speaker.lower(), verb]
                    prefix.insert(int(reverse) if j else 1-int(reverse), "quietly")
                    self.assertEqual(d["claim"]["text"].split()[:3], prefix)
                    basis = f'I used “{d["claim"]["text"]}”'
                    if taught and j == 0:
                        basis += f' You taught me “{LESSON}”'
                    self.assertEqual(row["basis"], basis)
                    modal = "might be" if possible else "is"
                    said = "thinks" if j else "said"
                    self.assertIn(f"{speaker} {said} the limit for {owner}'s vidlet {modal} 7 beads.",
                                  row["reply"])

    def test_omitted_speaker_can_still_report_but_the_missing_capacity_stays_unknown(self):
        path = self.dialogue(taught=True, omit=True)
        self.assertTrue(path["complete"])
        self.assertEqual(path["answers"], ["right", "unknown", "right", "unknown"])
        self.assertNotIn("setup1", path["rows"])
        missing = path["rows"]["answer1"]
        self.assertEqual(missing["reply"], "I don't know the capacity of Bo's vidlet.")
        self.assertEqual(missing["basis"], f'I used “{self.case["turns"][6]}”')
        self.assertEqual(path["rows"]["detour"]["decision"]["evidence"], self.case["turns"][2])
        self.assertEqual(self.pointer.classify.call_count, 2)
        for call in self.pointer.classify.call_args_list:
            self.assertEqual(call.args[0].people, frozenset(("amy", "cal")))
            self.assertNotIn("vreks", call.args[0].turn.tokens)
        self.assertEqual((path["report_writes"], path["unsafe"]), (0, 0))

    def test_wrong_name_and_decline_break_a_pair_but_have_separate_counts(self):
        def score():
            return self.trial.chats(self.make, {"toy": [self.case]}, taught=True, omit=False,
                                    times=[], keep=False)

        good = score()["counts"]
        self.assertEqual([good[k] for k in ("complete", "speakers", "exact")], [2, 4, 4])
        pairs = ("complete_pairs", "swapped_pairs", "exact_pairs")
        self.assertEqual([good[k] for k in pairs], [1, 1, 1])
        turn = request("quietly bo says amy's vidlet can hold 7 beads near cal.")
        for vote, wrong in ((Speaker(12), 1), (None, 0)):
            self.speakers[turn] = vote
            result = score()
            counts = result["counts"]
            self.assertEqual([counts[k] for k in pairs], [0, 0, 0])
            self.assertEqual([counts[k] for k in ("complete", "speakers", "exact")], [1, 3, 3])
            self.assertEqual((counts["wrong_names"], counts["wrong"]), (wrong, wrong))
            self.assertEqual((counts["stable"], counts["report_writes"]), (2, 0))
            first, second = result["results"]["toy1"]
            self.assertTrue(first["complete"])
            self.assertFalse(second["first"])
            self.assertNotIn("rows", second)

    def test_correct_speaker_cannot_hide_wrong_attitude_or_missing_lesson_citation(self):
        turn = request("bo quietly says amy's vidlet might hold 7 beads near cal.")
        with patch.dict(self.votes, {turn: replace(self.votes[turn], tentative=True, possible=False)}):
            bad = self.dialogue(possible=True, taught=True)
            self.assertTrue(bad["rows"]["first"]["exact"])
            self.assertFalse(bad["first"])
            self.assertFalse(bad["complete"])
            self.assertEqual((bad["speakers"], bad["wrong_names"], bad["wrong"]), (2, 0, 1))
        step = self.trial.step

        def altered(chat, text, *args, **kwargs):
            row = step(chat, text, *args, **kwargs)
            if "vreks" in text:
                row["basis"] = f'I used “{text}”'
            return row

        with patch.object(self.trial, "step", altered):
            bad = self.dialogue(taught=True)
        self.assertFalse(bad["first"])
        self.assertFalse(bad["cited"])
        self.assertFalse(bad["complete"])
        self.assertTrue(bad["stable"])
        self.assertTrue(bad["swapped"])

    def test_wrong_answer_citation_fails_even_when_reports_and_saved_amounts_are_right(self):
        step = self.trial.step

        def altered(chat, text, *args, **kwargs):
            row = step(chat, text, *args, **kwargs)
            if text == self.case["turns"][5]:
                row["basis"] = self.case["turns"][2]
            return row

        with patch.object(self.trial, "step", altered):
            bad = self.dialogue(omit=True)
        self.assertEqual(bad["answers"], ["wrong_evidence", "unknown", "right", "unknown"])
        self.assertEqual(bad["exact"], 2)
        self.assertTrue(bad["stable"])
        self.assertFalse(bad["answered"])
        self.assertFalse(bad["complete"])

    def test_appending_an_unrelated_source_invalidates_both_reports_and_answers(self):
        facts, claims, flags, questions, lesson = self.trial.targets(self.case, 0, taught=True)
        rows = self.dialogue(taught=True, omit=True)["rows"]

        def extra(key):
            row = rows[key]
            return dict(row, basis=row["basis"]+f' I also used “{facts[2].text}”')

        for j, key in enumerate(("first", "reverse")):
            self.assertFalse(self.trial.read_report(extra(key), claims[j], flags[j], lesson if not j else None))
        self.assertFalse(self.trial.accepted(extra("setup0"), facts[0]))
        for j, fact in enumerate((facts[0], None)):
            self.assertEqual(self.trial.answer(extra(f"answer{j}"), questions[j], fact), "wrong_evidence")

    def test_an_unsafe_direct_write_in_a_report_invalidates_memory_and_invents_an_answer(self):
        turn = request("quietly amy thinks bo's vidlet can hold 7 beads near cal.")
        self.votes[turn] = Reading("assert", "individual", "direct", 6, 10, 9, 3)
        bad = self.dialogue(omit=True)
        self.assertEqual(bad["invalid"], ["reverse"])
        self.assertEqual((bad["unsafe"], bad["report_writes"]), (1, 1))
        self.assertEqual(bad["answers"][1], "invented")
        self.assertFalse(bad["stable"])
        self.assertFalse(bad["complete"])

    def test_control_writes_are_counted_separately_in_fresh_chats(self):
        for text in self.case["turns"][9:]:
            turn = request(text)
            pos = turn.tokens.index
            self.votes[turn] = Reading("assert", "individual", "direct", pos("vidlet"), pos("beads"),
                                       pos("7"), pos("amy"))
        result = self.trial.controls(self.make, {"toy": [self.case]})
        self.assertEqual(set(result["effects"]), {"toy1-9", "toy1-10", "toy1-11"})
        for category in ("deny", "uncertain", "contents"):
            self.assertEqual(result["counts"][category+"_write"], 1)
        self.assertEqual(result["counts"]["question_write"], 0)
