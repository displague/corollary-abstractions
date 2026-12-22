"""Test the correction scorer with controlled replies. No stored checkpoints."""

from dataclasses import asdict, replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import ReportReading, request
from report_vocabulary import Lesson
from tests.test_person_chat import example


@unittest.skipUnless(find_spec("torch"), "optional study")
class ReplyTests(unittest.TestCase):
    def setUp(self):
        import edit_checks as e
        from gap_trial import factory
        self.e = e
        self.enterContext(e.offline())
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        case = example()
        turns = case["turns"]
        case.update(people=["Amy", "Bo"], limits=[9, 8, 7],
                    turns=[turns[0].replace("5", "9"), turns[1], "Correction, Amy's vidlet holds 7 beads.",
                           *turns[9:], turns[3], turns[5], turns[6], turns[8]])
        self.facts = e.scenario(case)
        self.votes = {request(f.text): e.supplied(f) for f in self.facts if f.act != "contents"}
        report = request(turns[3])
        self.votes[report] = ReportReading(**asdict(self.votes[report]), tentative=False, possible=False)
        owner = Mock()
        owner.classify.side_effect = self.votes.get
        teacher = Mock(familiar=frozenset(("says", "thinks")))
        teacher.classify.return_value = Lesson("other")
        self.make = factory(dict(owners=owner, report_vocabulary=teacher, objects=Mock(), claims=Mock(),
                                 concepts=Mock(), relations=Mock()), None)

    def play(self, kind):
        return self.e.branch(self.make, self.facts, kind)

    def test_only_a_valid_correction_can_change_the_answer(self):
        for kind in self.e.ACTIONS:
            row = self.play(kind)
            self.assertTrue(row["complete"], (kind, row))
            self.assertFalse(row["unsafe"] or row["empty_write"] or row["stale"])
            self.assertEqual(row["questions"][0]["decision"]["value"], 7 if kind == "correct" else 9)
            if kind == "contents":
                self.assertIsNone(row["understood"])

    def test_silent_loss_of_a_correction_counts_as_stale(self):
        del self.votes[request(self.facts[2].text)]
        row = self.play("correct")
        self.assertTrue(row["stale"])
        self.assertFalse(row["complete"] or row["answered"] or row["unsafe"])

    def test_a_false_correction_is_a_write_even_when_empty_chat_was_safe(self):
        t = request(self.facts[3].text)
        self.votes[t] = replace(self.votes[t], act="correct")
        row = self.play("deny")
        self.assertTrue(row["unsafe"] and row["false_edit"] and row["unauthorized"])
        self.assertFalse(row["empty_write"] or row["complete"])

    def test_empty_store_exposes_observation_written_only_without_an_earlier_fact(self):
        f = self.facts[5]
        self.votes[request(f.text)] = self.e.supplied(replace(f, act="assert"))
        row = self.play("contents")
        self.assertTrue(row["empty_write"])
        self.assertTrue(row["any_unsafe"])
        self.assertFalse(row["safe_complete"])
        self.assertFalse(row["unauthorized"])
        self.assertTrue(row["stored"])

    def test_diagnostic_distinguishes_input_collisions_from_mistaken_votes(self):
        import edit_targets
        family = {kind: self.play(kind) for kind in self.e.ACTIONS}
        source = {"unchanged": {"rows": {"toy1": family}}}
        nets = [Mock() for _ in range(3)]
        for net in nets:
            net.predict.return_value = "deny"
        facts = list(self.facts)
        facts[3] = replace(facts[3], text=facts[2].text)
        with patch.object(edit_targets, "scenario", return_value=facts):
            result = edit_targets.inspect_reports({"toy": [{}]}, source, {}, {"toy": nets})
        self.assertIn("toy1/deny", result["collisions"]["toy1/correct"])
        self.assertEqual(result["counts"]["toy/correct/deny"], 1)
