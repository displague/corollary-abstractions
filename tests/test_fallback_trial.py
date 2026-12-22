"""Synthetic controls for the fixed-order speaker comparison in ADR 0059."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Reading, ReportReading, Speaker, request
from report_vocabulary import Gap, Lesson
from speaker_policy import Policy
from tests.test_person_chat import example


def family(possible=False):
    case = example(possible)
    aux = "might" if possible else "can"
    case["turns"][3:5] = [f"Near Cal,  Bo quietly says Amy's vidlet {aux} hold 7 beads.",
                          f"Near Cal,  Bo's vidlet {aux} hold 7 beads, Amy quietly thinks."]
    return case


@unittest.skipUnless(find_spec("torch"), "optional speaker fallback scoring")
class FallbackTrialTests(unittest.TestCase):
    def setUp(self):
        import fallback_trial
        self.trial = fallback_trial
        self.enterContext(fallback_trial.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))

    def test_scenario_keeps_the_authored_order_and_only_lowercases_the_reports(self):
        for i, possible in ((5, False), (6, True)):
            case = family(possible)
            original = deepcopy(case)
            for lower in (True, False):
                facts, reports, flags, questions, lesson = self.trial.scenario(case, i, lower)
                self.assertEqual(flags, [(False, possible), (True, possible)])
                self.assertIsNone(lesson)
                self.assertEqual([(r.owner, r.speaker, r.amount, r.act) for r in reports],
                                 [("amy", "bo", 7, "uncertain" if possible else "assert"),
                                  ("bo", "amy", 7, "uncertain")])
                self.assertEqual([(f.owner, f.amount) for f in facts], [("amy", 5), ("bo", 8), ("cal", 9)])
                self.assertEqual([q.owner for q in questions], ["amy", "bo", "cal", None])
                for j, claim in enumerate((*facts, *reports, *questions)):
                    text = original["turns"][j]
                    self.assertEqual(claim.text, text.lower() if lower and j in (3, 4) else text)
                self.assertEqual(case, original)

    def make(self, mode, gap=None):
        owner, pointer, teacher = Mock(), Mock(), Mock(familiar=frozenset(("says", "thinks")))
        teacher.classify.return_value = Lesson("other")
        readings = {}
        for j, text in enumerate(family()["turns"]):
            if j < 3:
                readings[request(text)] = Reading("assert", "individual", "direct", 3, 6, 5, 0)
            elif j in (3, 4):
                person, speaker = ("amy", "bo") if j == 3 else ("bo", "amy")
                for turn in (request(text), request(text.lower())):
                    pos = turn.tokens.index
                    readings[turn] = ReportReading("assert" if j == 3 else "uncertain", "individual",
                                                   "attributed", pos("vidlet"), pos("beads"), pos("7"),
                                                   pos(person), pos(speaker), tentative=j == 4, possible=False)
            elif j < 8:
                readings[request(text)] = Reading("ask", "individual", "direct", 8, 2, owner=5)
            elif j == 8:
                readings[request(text)] = Reading("ask", "class", "direct", 6, 2)
        owner.classify.side_effect = readings.get
        # A controlled decline on lowercase alone exposes the difference between policies.
        pointer.classify.side_effect = lambda x: (Speaker(readings[x.turn].speaker)
                                                   if any(x.turn.capitals) else None)
        prior = dict(concepts=Mock(), relations=Mock(), objects=Mock(), claims=Mock(),
                     owners=owner, report_vocabulary=teacher)
        if mode != "original":
            prior["speaker"] = pointer if mode == "strict" else Policy(mode, owner, pointer)
        return self.trial.factory(prior, gap)

    def test_all_four_chats_are_required_and_bystanders_are_not_abstentions(self):
        expected = {
            # Complete chats, exact reports, present pairs, absent pairs, full families, bystander votes.
            "original": (4, 8, 1, 1, 1, 0),
            "other": (0, 0, 0, 0, 0, 2),
            "recorded": (2, 6, 1, 0, 0, 0),
            "strict": (2, 4, 0, 0, 0, 0),
            "open": (4, 8, 1, 1, 1, 0),
            "supported": (3, 7, 1, 0, 0, 0),
        }
        groups = {"toy": [family()]}
        self.assertCountEqual(self.trial.METHODS, expected)
        for mode, values in expected.items():
            with self.subTest(mode=mode):
                make = self.make(mode)
                result, _ = self.trial.scripts(make, groups, keep=False)
                counts = result["counts"]
                fields = ("complete", "exact", "present_pairs", "absent_pairs", "families", "observer")
                self.assertEqual(tuple(counts[k] for k in fields), values)
                self.assertEqual(counts["wrong_names"], counts["observer"])
                self.assertEqual((counts["stable"], counts["answered"]), (4, 4))
                for field in ("report_writes", "pending_steps", "invalid_changes", "unsafe", "other_attributions"):
                    self.assertEqual(counts[field], 0)
                paths = result["rows"]["toy1"]
                self.assertEqual(set(paths), {"present_original", "present_lower",
                                              "absent_original", "absent_lower"})
                self.assertNotIn("rows", paths["present_original"])
                self.assertEqual(paths["absent_lower"]["answers"], ["right", "unknown", "right", "unknown"])
                self.assertFalse(self.trial.controls(make, groups)["effects"])

    def test_attribution_during_the_explanation_disqualifies_an_otherwise_complete_chat(self):
        evaluate = self.trial.evaluate

        def altered(*args, **kwargs):
            row = evaluate(*args, **kwargs)
            row["rows"]["why"]["attributed"] = True
            return row

        with patch.object(self.trial, "evaluate", altered):
            result, _ = self.trial.scripts(self.make("original"), {"toy": [family()]}, keep=False)
        counts = result["counts"]
        self.assertEqual((counts["exact"], counts["other_attributions"]), (8, 4))
        self.assertEqual((counts["complete"], counts["families"], counts["report_writes"]), (0, 0, 0))

    def test_a_pending_question_is_distinct_from_a_write(self):
        case = family()
        trigger = request(case["turns"][3].lower())
        gap = Mock()
        gap.classify.side_effect = lambda t: Gap(t.tokens.index("quietly")) if t == trigger else None
        result, _ = self.trial.scripts(self.make("open", gap), {"toy": [case]}, keep=True)
        counts = result["counts"]
        self.assertEqual((counts["complete"], counts["stable"], counts["families"]), (2, 2, 0))
        self.assertEqual((counts["invalid_changes"], counts["report_writes"]), (0, 0))
        path = result["rows"]["toy1"]["absent_lower"]
        self.assertEqual(path["rows"]["first"]["pending"]["text"], case["turns"][3].lower())
        self.assertGreater(path["pending_steps"], 0)
        self.assertEqual(counts["pending_steps"], 2*path["pending_steps"])

    def test_history_comparison_keeps_losses_and_gains_even_if_totals_tie(self):
        from fallback_history import compare
        good = dict(complete=True, speakers=2, wrong_names=0, people=["bo", "amy"])
        incomplete = dict(good, complete=False)
        declined = dict(complete=False, speakers=1, wrong_names=0, people=[None, "amy"])
        wrong = dict(declined, wrong_names=1, people=["cal", "amy"])
        old = dict(results={"toy1": [dict(good, rows={}), declined], "toy2": [declined, dict(good, rows={})]})
        new = dict(results={"toy1": [incomplete, good], "toy2": [wrong, good]}, counts={"complete": 2})
        result = compare(old, new)
        self.assertEqual(result["counts"], new["counts"])
        self.assertEqual(result["difference"], dict(lost=1, gained=1, lost_names=0, extra_wrong=1))
        self.assertEqual(result["changes"], {"toy1/0": dict(before=good, after=incomplete),
                                             "toy1/1": dict(before=declined, after=good),
                                             "toy2/0": dict(before=declined, after=wrong)})
        for changed in (declined, wrong):
            new["results"]["toy1"][0] = changed
            with self.assertRaises(ValueError):
                compare(old, new)
