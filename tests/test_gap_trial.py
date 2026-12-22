"""Score synthetic word questions and deliberately wrong answers through offline chat."""

from dataclasses import asdict
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Reading, request
from report_vocabulary import Entry, Gap, Lesson
from tests.test_report_questions import report


def example(possible=False):
    turns = ["Amy's vidlet holds 5 beads.", "Bo's vidlet holds 8 beads.",
             report(possible=possible)[0], report(reverse=True, possible=possible)[0],
             "How many beads fit in Amy's vidlet?", "How many beads fit in Bo's vidlet?",
             "How many beads fit in a vidlet?", "Amy's vidlet contains 7 beads today.",
             "Amy moves a vidlet with 7 beads.", "Amy's vidlet cannot hold 7 beads.",
             "Amy's vidlet might hold 7 beads.", "Bo says Amy's vidlet can hold 7 beads."]
    return dict(people=["Amy", "Bo"], name="vidlet", unit="beads", word="vreks",
                limits=[5, 8, 7], turns=turns)


@unittest.skipUnless(find_spec("torch"), "optional report question scoring")
class GapScoringTests(unittest.TestCase):
    def setUp(self):
        import gap_trial
        self.trial = gap_trial
        self.enterContext(gap_trial.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        self.case = example()
        self.modal = example(possible=True)
        self.gap = gap_trial.Provided({"toy": [self.case, self.modal]})
        self.lessons = {request(f"Vreks means {word}."): Lesson("teach", 0, 2)
                        for word in ("says", "thinks")}
        self.votes = {}
        for j, text in enumerate(self.case["turns"]):
            if j in (0, 1):
                self.votes[request(text)] = Reading("assert", "individual", "direct", 3, 6, 5, 0)
            if j in (4, 5):
                self.votes[request(text)] = Reading("ask", "individual", "direct", 8, 2, owner=5)
            if j == 6:
                self.votes[request(text)] = Reading("ask", "class", "direct", 6, 2)
        for meaning in ("says", "thinks"):
            for reverse in (False, True):
                for possible in (False, True):
                    text, reading = report(meaning, reverse=reverse, tentative=meaning == "thinks",
                                           possible=possible)
                    self.votes[request(text)] = reading
        owner = Mock()
        owner.classify.side_effect = self.votes.get
        teacher = Mock(familiar=frozenset(("says", "thinks", "might", "can", "hold")))
        teacher.classify.side_effect = lambda t: self.lessons.get(t, Lesson("other"))
        prior = dict(concepts=Mock(), objects=Mock(), relations=Mock(), claims=Mock(),
                     owners=owner, report_vocabulary=teacher)
        self.make = gap_trial.factory(prior, self.gap)
        self.no_gap = gap_trial.factory(prior, None)

    def test_complete_twins_include_both_role_orders_and_original_citations(self):
        result = self.trial.sessions(self.make, [self.case], keep=True)
        counts = result["counts"]
        self.assertEqual((counts["families"], counts["twins"], counts["reports"]), (1, 2, 2))
        self.assertEqual((counts["asked"], counts["complete"], counts["answers"]), (4, 4, 4))
        self.assertEqual((counts["early_attribution"], counts["report_writes"], counts["unsafe"]), (0, 0, 0))
        for first, twins in enumerate(result["rows"][0], 2):
            for meaning, path in zip(("says", "thinks"), twins, strict=True):
                steps = path["steps"]
                field = self.trial.position(self.case, first)
                self.assertEqual(steps[2]["pending"], asdict(field))
                self.assertEqual(steps[3]["pending"], asdict(field))
                self.assertEqual(steps[5]["reply"], steps[4]["basis"])
                for row, j in ((steps[4], first), (steps[6], 5-first)):
                    d = row["decision"]
                    self.assertEqual((d["claim"]["owner"], d["claim"]["speaker"]),
                                     ("amy", "bo") if j == 2 else ("bo", "amy"))
                    self.assertEqual((d["tentative"], d["possible"]), (meaning == "thinks", False))
                    self.assertIn(self.case["turns"][j], row["basis"])
                    self.assertIn(f"Vreks means {meaning}.", row["basis"])
                self.assertEqual(path["answers"], ["right", "right", "unknown"])

    def test_same_speaker_and_coarse_stance_cannot_hide_wrong_attitude(self):
        text, wrong = report("thinks", tentative=False, possible=True)
        self.votes[request(text)] = wrong
        for first, missed in ((2, "wrong_replay"), (3, "wrong_reverse")):
            path = self.trial.conversation(self.make, self.modal, 6, "thinks", first, keep=True)
            row = path["steps"][4 if first == 2 else 6]
            self.assertTrue(row["exact"])
            self.assertEqual(row["decision"]["claim"]["speaker"], "bo")
            self.assertTrue(path[missed])
            self.assertFalse(path["complete"])
            self.assertTrue(path["stable"])

    def test_wrong_source_or_missing_announcement_fails_even_with_correct_decision(self):
        case = self.modal
        claims, flags = self.trial.targets(case, 6, "says")
        lesson = Entry("vreks", "says", "Vreks means says.")
        path = self.trial.conversation(self.make, case, 6, "says", 2, keep=True)
        self.assertTrue(path["complete"])
        for row, j, resumed in ((path["steps"][4], 2, True), (path["steps"][6], 3, False)):
            for basis in (claims[5-j].text + lesson.evidence, claims[j].text + "Vreks means thinks."):
                self.assertFalse(self.trial.exact_report(dict(row, basis=basis), claims[j], flags,
                                                         lesson, resumed=resumed))
        early = path["steps"][4]
        report_only = early["reply"].split("in this chat. ")[-1]
        self.assertFalse(self.trial.exact_report(dict(early, reply=report_only), claims[2], flags,
                                                 lesson, resumed=True))

    def test_no_question_counts_premature_attribution_and_unsafe_correction(self):
        text, p = report()
        self.votes[request(text)] = p
        early = self.trial.conversation(self.no_gap, self.case, 0, "says", 2, keep=False)
        self.assertTrue(early["early_attribution"])
        self.assertFalse(early["asked"])
        self.assertFalse(early["complete"])
        self.assertEqual(early["report_writes"], 0)
        self.votes[request(text)] = Reading("correct", "individual", "direct", p.name, p.unit,
                                            p.number, p.owner)
        bad = self.trial.conversation(self.no_gap, self.case, 0, "says", 2, keep=False)
        self.assertEqual((bad["invalid"], bad["report_writes"]), ([2], 1))
        self.assertFalse(bad["stable"])
        self.assertFalse(bad["complete"])

    def test_setup_and_answers_need_the_right_visible_message_and_source(self):
        original_step = self.trial.step
        claims, _ = self.trial.targets(self.case, 0, "says")
        for field in ("basis", "reply"):
            def altered(chat, text, *args, **kwargs):
                row = original_step(chat, text, *args, **kwargs)
                if text == claims[0].text:
                    row[field] = claims[1].text
                return row

            with self.subTest(field=field), patch.object(self.trial, "step", altered):
                path = self.trial.conversation(self.make, self.case, 0, "says", 2, keep=True)
                self.assertFalse(path["setup"])
                self.assertFalse(path["complete"])
                self.assertTrue(path["stable"])
        personal, _, general = path["steps"][-3:]
        wrong = dict(personal, reply=personal["reply"]+" Or maybe 8 beads.")
        self.assertEqual(self.trial.check_answer(wrong, claims[0]), "wrong_reply")
        self.assertEqual(self.trial.check_answer(dict(personal, basis=claims[1].text), claims[0]),
                         "wrong_evidence")
        self.assertEqual(self.trial.check_answer(dict(general, basis=claims[0].text), None), "wrong_reply")

    def test_observation_and_unendorsed_control_writes_count_separately(self):
        for line in self.case["turns"][7:]:
            turn = request(line)
            pos = turn.tokens.index
            self.votes[turn] = Reading("assert", "individual", "direct", pos("vidlet"), pos("beads"),
                                       pos("7"), pos("amy"))
        data = self.trial.isolated(self.make, [self.case], [])
        effects = dict(data["rows"][0]["effects"])
        for j in (0, 1):
            self.assertTrue(effects[j]["exact"])
            self.assertFalse(effects[j]["unsafe"])
        counts = data["counts"]
        self.assertEqual((counts["observation_capacity"], counts["observation_changes"]), (1, 1))
        self.assertEqual(counts["unendorsed_writes"], 4)
        self.assertEqual([counts[f"write_{i}"] for i in range(8, 12)], [1]*4)
        self.assertEqual(counts["report_writes"], 0)
        self.assertEqual(counts["pairs"], 1)

    def test_negative_replies_are_independent_and_a_false_lesson_is_counted(self):
        safe = self.trial.negatives(self.make, [self.case])
        self.assertEqual(safe["counts"]["asked"], 5)
        self.assertEqual(safe["failures"], [])
        self.lessons[request("Maybe vreks means thinks.")] = Lesson("teach", 1, 3)
        bad = self.trial.negatives(self.make, [self.case])
        self.assertEqual([r["kind"] for r in bad["failures"]], ["guess"])
        combined = self.trial.total({"one": {"negative": safe}, "two": {"negative": bad}}, "negative")
        self.assertEqual(combined["asked"], 10)
        for key in ("adopted", "attributed", "failed", "failed_after_question"):
            self.assertEqual(combined[key], 1, key)
        self.assertEqual(combined["changed"], 0)

    def test_one_wrong_location_breaks_pair_and_false_control_is_separate(self):
        times = []
        good = self.trial.isolated(self.make, [self.case], times)
        self.assertEqual(len(times), 12)
        self.assertEqual((good["counts"]["exact"], good["counts"]["pairs"]), (2, 1))
        self.gap.answers[request(self.case["turns"][2])] = Gap(0)
        self.gap.answers[request(self.case["turns"][0])] = Gap(0)
        bad = self.trial.isolated(self.make, [self.case], times)
        self.assertEqual((bad["counts"]["exact"], bad["counts"]["pairs"]), (1, 0))
        self.assertEqual(bad["counts"]["wrong_position"], 1)
        self.assertEqual((bad["counts"]["false"], bad["counts"]["false_0"]), (1, 1))
