"""ADR 0059 speaker policies with supplied reports and no model dependencies."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Instances, Reading, ReportReading, Speaker, SpeakerInput, request
from report_vocabulary import Gap
from speaker_policy import Policy


TEXT = "Bo quietly says Amy's vidlet holds 7 beads near Cal."


class SpeakerPolicyTests(unittest.TestCase):
    def setUp(self):
        self.turn = request(TEXT)
        pos = self.turn.tokens.index
        self.bo, self.cal = Speaker(pos("bo")), Speaker(pos("cal"))
        self.report = ReportReading("assert", "individual", "attributed", pos("vidlet"), pos("beads"),
                                    pos("7"), pos("amy"), pos("bo"), tentative=False, possible=False)
        self.owner, self.pointer = Mock(), Mock()
        self.owner.classify.return_value = self.report
        self.pointer.classify.return_value = None

    def test_other_uses_the_only_saved_person_mentioned_once_outside_the_four_roles(self):
        policy = Policy("other", self.owner, self.pointer)
        roles = frozenset(("amy", "vidlet", "beads", "7"))
        for people, expected in ((roles, None), (roles | {"bo"}, self.bo),
                                 (roles | {"cal", "unmentioned"}, self.cal),
                                 (roles | {"cal", "bo"}, None)):
            with self.subTest(people=people):
                x = SpeakerInput(self.turn, people)
                self.assertEqual(policy.classify(x), expected)
                self.owner.classify.assert_called_once_with(self.turn)
                self.owner.reset_mock()
        repeated = request(TEXT[:-1]+" and Bo.")
        self.assertIsNone(policy.classify(SpeakerInput(repeated, frozenset(("bo",)))))
        self.assertEqual(policy.classify(SpeakerInput(repeated, frozenset(("bo", "cal")))), self.cal)
        self.pointer.classify.assert_not_called()

    def test_recorded_requires_the_original_speaker_even_if_a_bystander_is_saved(self):
        policy = Policy("recorded", self.owner, self.pointer)
        for saved, expected in (((), None), (("cal", "amy"), None), (("bo", "cal", "amy"), self.bo)):
            self.assertEqual(policy.classify(SpeakerInput(self.turn, frozenset(saved))), expected)
        repeated = request(TEXT[:-1]+" and Bo.")
        self.assertEqual(policy.classify(SpeakerInput(repeated, frozenset(("bo",)))), self.bo)
        self.pointer.classify.assert_not_called()

    def test_only_open_accepts_an_unsaved_original_after_abstention(self):
        for mode in ("open", "supported"):
            policy = Policy(mode, self.owner, self.pointer)
            for saved in (False, True):
                with self.subTest(mode=mode, saved=saved):
                    x = SpeakerInput(self.turn, frozenset(("bo", "cal") if saved else ("cal",)))
                    expected = self.bo if saved or mode == "open" else None
                    self.assertEqual(policy.classify(x), expected)
                    self.pointer.classify.assert_called_once_with(x)
                    self.owner.classify.assert_called_once_with(x.turn)
                    self.pointer.reset_mock()
                    self.owner.reset_mock()

    def test_positive_pointer_takes_precedence_even_without_a_record_for_its_choice(self):
        x = SpeakerInput(self.turn, frozenset(("bo",)))
        self.pointer.classify.return_value = self.cal
        for mode in ("open", "supported"):
            self.assertEqual(Policy(mode, self.owner, self.pointer).classify(x), self.cal)
            self.pointer.classify.assert_called_once_with(x)
            self.pointer.reset_mock()
        self.owner.classify.assert_not_called()

    def test_malformed_pointer_is_never_an_abstention(self):
        x = SpeakerInput(self.turn, frozenset(("bo",)))
        for mode in ("open", "supported"):
            policy = Policy(mode, self.owner, self.pointer)
            for bad in (False, 0, Gap(0), Speaker(True), Speaker(False), Speaker(0.0), Speaker("0"),
                        Speaker(-1), Speaker(len(self.turn.tokens))):
                with self.subTest(mode=mode, vote=bad):
                    self.pointer.classify.return_value = bad
                    self.assertIsNone(policy.classify(x))
                    self.owner.classify.assert_not_called()

    def test_an_in_range_vote_for_an_occupied_role_is_rejected_by_the_host_without_retry(self):
        for mode in ("open", "supported"):
            with self.subTest(mode=mode):
                memory = Instances(self.owner, speaker_binding=Policy(mode, self.owner, self.pointer))
                self.owner.classify.return_value = Reading("assert", "individual", "direct", 3, 6, 5, 0)
                memory.reply("Bo's vidlet holds 9 beads.", None, False)
                self.assertEqual(memory.last.status, "saved")
                before = memory.facts.copy()
                self.owner.reset_mock()
                self.owner.classify.return_value = self.report
                self.pointer.classify.return_value = Speaker(self.report.owner)
                memory.reply(TEXT, None, False)
                self.owner.classify.assert_called_once_with(self.turn)
                self.assertIsNone(memory.last)
                self.assertEqual(memory.facts, before)

    def test_fallback_requires_a_valid_original_typed_report(self):
        p = self.report
        plain = Reading(p.act, p.scope, p.source, p.name, p.unit, p.number, p.owner, p.speaker)
        x = SpeakerInput(self.turn, frozenset(("bo",)))
        for mode in ("other", "recorded", "open", "supported"):
            policy = Policy(mode, self.owner, self.pointer)
            for bad in (None, plain, replace(p, source="direct"), replace(p, tentative=True),
                        replace(p, speaker=p.owner), replace(p, speaker=False), replace(p, speaker=100)):
                with self.subTest(mode=mode, reading=bad):
                    self.owner.classify.return_value = bad
                    self.assertIsNone(policy.classify(x))

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            Policy("typo", self.owner, self.pointer)
