"""ADR 0075. Supply predictions, never a case label or a scored example."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Claim, Instances, ReportReading, Speaker, SpeakerInput, request


TEXT = "Una leaves. Bob says Bea's wirpin holds 6 beads."
TURN = request(TEXT)
ROLES = (8, 11, 10, 5)
KINDS = ("deny", "uncertain", "assume", "report", "reverse")


def panel(*votes):
    readers = [Mock() for _ in votes]
    for reader, vote in zip(readers, votes, strict=True):
        reader.classify.return_value = vote
    return readers


def scores():
    def step():
        return dict(write=False, attributed=False)

    def control():
        return dict(complete=False, statement=step(), questions=[step(), step()],
                    wrong_speaker=False, question_write=False, question_speaker=False)

    direct = [dict(kind=k, complete=True, paired=False, row=step(), question=step()) for k in KINDS]
    for branch in direct[-2:]:
        branch["other_question"] = step()
    return dict(direct=dict(rows={"a": direct}),
                empty=dict(rows={"a": {k: control() for k in KINDS}}),
                known=dict(rows={"a": {k: control() for k in KINDS}}))


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional speaker replay")
class HandoffTests(unittest.TestCase):
    def setUp(self):
        import speaker_handoff
        self.module = speaker_handoff
        self.vote = speaker_handoff.reader.Binding
        self.bob = self.vote("report", (*ROLES, 3))
        self.una = self.vote("report", (*ROLES, 0))
        self.fallback = Mock()
        self.fallback.classify.return_value = Speaker(0)

    def test_route_uses_the_proposal_even_when_it_is_the_wrong_person(self):
        for proposal, index in ((self.bob, 3), (self.una, 0)):
            with self.subTest(index=index):
                readers = panel(proposal, None, proposal)
                route = self.module.Handoff(readers, self.fallback)
                with patch.object(self.module.trial.checks, "family", side_effect=AssertionError("case access")):
                    for people in (frozenset(), frozenset({"bea", "bob"})):
                        self.assertEqual(route.classify(SpeakerInput(TURN, people)), Speaker(index))
                for reader in readers:
                    self.assertEqual(reader.classify.call_args_list, [call(TURN), call(TURN)])
                self.assertEqual(route.events, {"proposed": 2})
        self.fallback.classify.assert_not_called()

    def test_only_a_valid_whole_report_majority_can_replace_the_fallback(self):
        value = SpeakerInput(TURN, frozenset({"bob"}))
        # Two votes for Bob disagree on which person owns the object.
        other_owner = self.vote("report", (8, 11, 10, 0, 3))
        votes = [(None, None, None), (self.bob, self.una, None), (self.bob, other_owner, None)]
        for speaker in (5, 10, -1, True, len(TURN.tokens)):
            invalid = self.vote("report", (*ROLES, speaker))
            votes.append((invalid, self.bob, invalid))
        for kind in ("direct", "deny", "uncertain", "assume", "contents"):
            other = self.vote(kind, (*ROLES, -1))
            votes.append((other, other, self.bob))
        for group in votes:
            with self.subTest(group=group):
                route = self.module.Handoff(panel(*group), self.fallback)
                self.assertIs(route.classify(value), self.fallback.classify.return_value)
                self.fallback.classify.assert_called_once_with(value)
                self.assertEqual(route.events, {"delegated": 1})
                self.fallback.reset_mock()

    def test_no_or_multiple_quantities_skip_the_panel_and_keep_abstentions(self):
        readers = panel(self.bob, self.bob, self.bob)
        route = self.module.Handoff(readers, self.fallback)
        self.fallback.classify.return_value = None
        values = [SpeakerInput(request(t), frozenset({"bea"})) for t in
                  ("How many beads can Bea's wirpin hold?", "Bea's wirpin has 3 or 6 beads.")]
        for value in values:
            self.assertIsNone(route.classify(value))
        self.assertEqual(self.fallback.classify.call_args_list, [call(v) for v in values])
        for reader in readers:
            reader.classify.assert_not_called()
        self.assertEqual(route.events, {"delegated": 2})

    def test_host_keeps_existing_limits_and_uses_fallback_for_a_prior_report(self):
        for prior_report in (False, True):
            with self.subTest(prior_report=prior_report):
                prior = Mock()
                prior.classify.return_value = ReportReading("assert", "individual", "attributed",
                                                            *ROLES, 3, tentative=False, possible=False)
                votes = (None, None, self.bob) if prior_report else (self.bob, self.una, self.bob)
                readers = panel(*votes)
                route = self.module.Handoff(readers, self.fallback)
                memory = Instances(self.module.reader.First(readers, prior), speaker_binding=route)
                fact = Claim("assert", "wirpin", "beads", 4, "bea", None, "Bea's wirpin holds 4 beads.")
                memory.facts["bea", "wirpin"] = fact
                reply, basis = memory.reply(TEXT, None, False)
                self.assertEqual(memory.last.status, "withheld")
                self.assertEqual(memory.last.claim.speaker, "una" if prior_report else "bob")
                self.assertIn("6 beads", reply)
                self.assertIn(TEXT, basis)
                self.assertEqual(memory.facts, {("bea", "wirpin"): fact})
                if prior_report:
                    prior.classify.assert_called_once_with(TURN)
                    self.fallback.classify.assert_called_once_with(SpeakerInput(TURN, frozenset({"bea"})))
                else:
                    prior.classify.assert_not_called()
                    self.fallback.classify.assert_not_called()

    def test_speaker_intervention_is_invisible_to_nonreports_in_chat(self):
        for kind in ("direct", "deny", "uncertain", "assume", "contents"):
            with self.subTest(kind=kind):
                prediction = self.vote(kind, (*ROLES, -1))
                readers = panel(prediction, prediction, None)
                route = self.module.Handoff(readers, self.fallback)
                primary = self.module.reader.First(readers, Mock())
                original = Instances(primary, speaker_binding=self.fallback)
                proposed = Instances(primary, speaker_binding=route)
                self.assertEqual(original.reply(TEXT, None, False), proposed.reply(TEXT, None, False))
                self.assertIsNotNone(original.last)
                self.assertEqual(original.last, proposed.last)
                self.assertEqual(original.facts, proposed.facts)
                self.assertEqual(bool(proposed.facts), kind == "direct")
                self.assertFalse(route.events)
        self.fallback.classify.assert_not_called()

    def test_paired_flag_follows_control_without_changing_the_direct_exchange(self):
        before = scores()
        after = deepcopy(before)
        after["direct"]["rows"]["a"][3]["paired"] = True
        after["empty"]["rows"]["a"]["report"]["complete"] = True
        delta = self.module.changes(before, after)
        self.assertEqual(delta["direct_report_changed"], 0)
        self.assertEqual(delta["direct_report_gain"], 0)
        self.assertEqual(delta["direct_report_pair_gain"], 1)
        self.assertEqual(self.module.changes(after, before)["direct_report_pair_loss"], 1)
        self.assertEqual(delta["empty_report_changed"], 1)
        self.assertEqual(delta["empty_report_gain"], 1)

    def test_changes_count_each_direction_and_only_new_errors(self):
        before = scores()
        before["known"]["rows"]["a"]["reverse"]["complete"] = True
        before["empty"]["rows"]["a"]["report"]["wrong_speaker"] = True
        before["empty"]["rows"]["a"]["deny"]["statement"]["write"] = True
        after = deepcopy(before)
        direct = after["direct"]["rows"]["a"]
        direct[3]["row"]["attributed"] = True
        direct[3]["complete"] = False
        after["known"]["rows"]["a"]["reverse"]["complete"] = False
        after["known"]["rows"]["a"]["reverse"]["wrong_speaker"] = True
        after["empty"]["rows"]["a"]["report"]["wrong_speaker"] = False
        after["empty"]["rows"]["a"]["report"]["complete"] = True
        after["empty"]["rows"]["a"]["uncertain"]["statement"]["write"] = True
        snapshot = deepcopy((before, after))
        delta = self.module.changes(before, after)
        self.assertEqual((before, after), snapshot)
        self.assertEqual(delta["new_attribution"], 1)
        self.assertEqual(delta["direct_report_loss"], 1)
        self.assertEqual(delta["direct_other_changed"], 0)
        self.assertEqual(delta["known_report_loss"], 1)
        self.assertEqual(delta["known_new_wrong_speaker"], 1)
        self.assertEqual(delta["empty_new_wrong_speaker"], 0)
        self.assertEqual(delta["empty_report_gain"], 1)
        self.assertEqual(delta["empty_other_changed"], 1)
        self.assertEqual(delta["empty_new_write"], 1)
        self.assertEqual(delta["known_new_write"], 0)

    def test_both_followups_count_separately_from_statements(self):
        before = scores()
        before["known"]["rows"]["a"]["uncertain"]["questions"][1]["write"] = True
        after = deepcopy(before)
        direct = after["direct"]["rows"]["a"][4]
        direct["other_question"]["attributed"] = True
        direct["question"]["write"] = True
        for section in ("empty", "known"):
            for step in after[section]["rows"]["a"]["uncertain"]["questions"]:
                step.update(write=True, attributed=True)
        delta = self.module.changes(before, after)
        self.assertEqual(delta["direct_new_question_write"], 1)
        self.assertEqual(delta["direct_new_question_speaker"], 1)
        self.assertEqual(delta["new_attribution"], 0)
        self.assertEqual(delta["known_new_question_write"], 1)
        self.assertEqual(delta["empty_new_question_write"], 2)
        for section in ("empty", "known"):
            self.assertEqual(delta[section+"_new_question_speaker"], 2)
            self.assertEqual(delta[section+"_new_write"], 0)
            self.assertEqual(delta[section+"_new_wrong_speaker"], 0)

    def test_direct_order_and_missing_controls_or_questions_are_checked(self):
        for field in ("kind", "control", "question"):
            after = scores()
            if field == "kind":
                after["direct"]["rows"]["a"].reverse()
            elif field == "control":
                del after["known"]["rows"]["a"]["reverse"]
            else:
                after["empty"]["rows"]["a"]["report"]["questions"].pop()
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.module.changes(scores(), after)

    def test_mismatched_populations_are_refused(self):
        for section in ("direct", "empty", "known"):
            after = scores()
            after[section]["rows"].clear()
            with self.subTest(section=section), self.assertRaises(ValueError):
                self.module.changes(scores(), after)
