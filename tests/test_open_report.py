"""A missing speaker can only be filled by a live, validated pointer in offline chat."""

from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import (CheckAssertion, Claim, OpenReport, Reading, ReportDecision, ReportReading,
                   Speaker, SpeakerInput, _addressed, interpret, request)
from reader_registry import Registry
from report_vocabulary import Entry, Gap, Lesson, Pending


ALIAS = "Bo quietly vreks Amy's vidlet might hold 7 beads."
FAMILIAR = ALIAS.replace("vreks", "thinks")
LESSON = "Vreks means thinks."


def frame(text=FAMILIAR, owner="amy", *, tentative=True, possible=True):
    pos = request(text).tokens.index
    act = "uncertain" if tentative or possible else "assert"
    return OpenReport(act, "individual", "attributed", pos("vidlet"), pos("beads"),
                      pos("7"), pos(owner), tentative=tentative, possible=possible)


class OpenReportTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        for endpoint in ("socket.socket.connect", "local_dialogue.request"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        self.owner, self.speaker, self.backup = Mock(), Mock(), Mock()
        teacher = Mock(familiar=frozenset(("says", "thinks", "can", "might", "hold", "holds")))
        teacher.classify.side_effect = lambda t: (Lesson("teach", 0, 2) if t == request(LESSON)
                                                  else Lesson("other"))
        gap = Mock()
        gap.classify.side_effect = lambda t: Gap(t.tokens.index("vreks")) if "vreks" in t.tokens else None
        registry = Registry()
        for name, reader in (("owners", self.owner), ("report_vocabulary", teacher), ("report_gap", gap),
                             ("concepts", self.backup), ("relations", Mock()), ("objects", Mock()),
                             ("claims", Mock())):
            registry.register(name, 1, "supplied", lambda r=reader: r)
        self.unbound = Chat(lessons=True, registry=registry)
        registry.register("speaker", 1, "supplied", lambda: self.speaker)
        self.chat = Chat(lessons=True, registry=registry)
        self.owner.classify.return_value = frame()
        self.speaker.classify.return_value = Speaker(0)

    @property
    def memory(self):
        return self.chat.concepts.instances

    def save(self, name, value):
        self.owner.classify.return_value = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        self.chat.reply(f"{name}'s vidlet holds {value} beads.")
        self.assertEqual(self.memory.last.status, "saved")

    def assert_declined(self, chat, text):
        memory = chat.concepts.instances
        before = memory.facts.copy(), memory.disputes.copy(), chat.concepts.records.copy()
        reply = chat.reply(text)
        self.assertNotIn("the limit for", reply)
        self.assertIsNone(memory.last)
        self.assertIsNone(memory.pending_word)
        self.assertEqual((memory.facts, memory.disputes, chat.concepts.records), before)
        self.backup.classify.assert_not_called()

    def test_open_frame_is_never_itself_an_interpretable_report(self):
        turn = request(FAMILIAR)
        p = frame()
        self.assertIs(type(p.speaker), int)
        self.assertEqual(p.speaker, -1)
        for value in (p, replace(p, speaker=0)):
            self.assertIsNone(interpret(turn, value, FAMILIAR))
            self.assertIsNone(_addressed(turn, value, FAMILIAR))
        closed = ReportReading(**asdict(replace(p, speaker=0)))
        self.assertEqual(interpret(turn, closed, FAMILIAR).speaker, "bo")

    def test_missing_binding_cannot_complete_open_frames_or_change_closed_reports(self):
        self.assert_declined(self.unbound, FAMILIAR)
        self.assertIn("What does", self.unbound.reply(ALIAS))
        self.assert_declined(self.unbound, LESSON)
        self.assert_declined(self.unbound, ALIAS)
        self.owner.classify.return_value = ReportReading(**asdict(replace(frame(), speaker=0)))
        self.assertIn("Bo thinks", self.unbound.reply(FAMILIAR))
        self.assertEqual(self.unbound.concepts.instances.last.status, "withheld")
        self.speaker.classify.assert_not_called()

    def test_completion_preserves_both_flags_and_existing_facts_and_disputes(self):
        self.save("Amy", 5)
        self.owner.classify.return_value = CheckAssertion("assert", "individual", "direct",
                                                          3, 6, 5, 0, split=True)
        self.chat.reply("Amy's vidlet holds 8 beads.")
        self.assertEqual(self.memory.last.status, "clarify")
        facts, disputes = self.memory.facts.copy(), self.memory.disputes.copy()
        for tentative, possible in product((False, True), repeat=2):
            with self.subTest(tentative=tentative, possible=possible):
                verb, modal = ("thinks" if tentative else "says"), ("might" if possible else "can")
                text = f"Bo quietly {verb} Amy's vidlet {modal} hold 7 beads."
                p = frame(text, tentative=tentative, possible=possible)
                self.owner.classify.return_value = p
                reply = self.chat.reply(text)
                self.speaker.classify.assert_called_once_with(SpeakerInput(request(text), frozenset(("amy",))))
                self.speaker.reset_mock()
                claim = Claim(p.act, "vidlet", "beads", 7, "amy", "bo", text)
                self.assertEqual(self.memory.last, ReportDecision(claim, "withheld",
                                                                   tentative=tentative, possible=possible))
                speech, limit = ("thinks" if tentative else "said"), ("might be" if possible else "is")
                self.assertIn(f"Bo {speech} the limit for Amy's vidlet {limit} 7 beads.", reply)
                self.assertEqual(self.chat.reply("Why?"), f'I used “{text}”')
                self.assertEqual((self.memory.facts, self.memory.disputes), (facts, disputes))
                self.assertFalse(self.chat.concepts.records)

    def test_only_the_exact_missing_speaker_sentinel_can_request_completion(self):
        for value in (0, 1, False, -1.0, -2, None, "-1"):
            with self.subTest(speaker=value):
                self.owner.classify.return_value = replace(frame(), speaker=value)
                self.assert_declined(self.chat, FAMILIAR)
                self.speaker.classify.assert_not_called()

    def test_direct_assertion_can_save_but_a_completed_report_cannot(self):
        text = "Bo quietly says Amy's vidlet can hold 7 beads."
        self.owner.classify.return_value = frame(text, tentative=False, possible=False)
        self.chat.reply(text)
        self.assertEqual(self.memory.last.status, "withheld")
        self.assertFalse(self.memory.facts)
        self.assertFalse(self.chat.concepts.records)
        self.assertFalse(self.memory.disputes)
        self.speaker.reset_mock()
        self.save("Amy", 5)
        self.speaker.classify.assert_not_called()
        self.assertEqual(self.memory.facts["amy", "vidlet"].amount, 5)

    def test_a_pointer_cannot_repair_a_bad_frame_or_an_ordinary_missing_role(self):
        p = frame()
        for bad in (ReportReading(**asdict(p)), replace(p, scope="class", owner=-1),
                    replace(p, source="direct"), replace(p, act="assert"), replace(p, act="correct"),
                    replace(p, tentative=1), replace(p, possible=None), replace(p, owner=-1),
                    replace(p, owner=p.name), replace(p, owner=True), replace(p, name=0),
                    replace(p, unit=100), replace(p, number=p.number-1)):
            with self.subTest(frame=bad):
                self.owner.classify.return_value = bad
                self.assert_declined(self.chat, FAMILIAR)

    def test_abstaining_failed_or_malformed_pointers_do_not_authorize_any_action(self):
        class OtherSpeaker(Speaker):
            pass

        p = frame()
        for vote in (None, 0, Gap(0), OtherSpeaker(0), Speaker(False), Speaker(True), Speaker(0.0), Speaker("0"),
                     Speaker(-1), Speaker(100), Speaker(p.owner), Speaker(p.name), Speaker(p.unit),
                     Speaker(p.number), Speaker(request(FAMILIAR).tokens.index("'"))):
            with self.subTest(vote=vote):
                self.speaker.classify.return_value = vote
                self.assert_declined(self.chat, FAMILIAR)
        self.speaker.classify.side_effect = RuntimeError("unavailable")
        self.assert_declined(self.chat, FAMILIAR)

    def test_matching_lesson_resumes_then_reverses_with_original_citations(self):
        self.save("Amy", 5)
        self.assertIn("What does", self.chat.reply(ALIAS))
        self.assertEqual(self.memory.pending_word, Pending(ALIAS, 2))
        self.save("Bo", 8)
        self.speaker.classify.assert_not_called()
        facts = self.memory.facts.copy()
        reverse = "Bo's vidlet might hold 7 beads, Amy quietly vreks."
        for text, owner, speaker in ((ALIAS, "amy", "bo"), (reverse, "bo", "amy")):
            query = request(text.replace("vreks", "thinks"))
            self.owner.classify.return_value = frame(text, owner)
            self.speaker.classify.return_value = Speaker(query.tokens.index(speaker))
            reply = self.chat.reply(LESSON if text == ALIAS else text)
            self.owner.classify.assert_called_with(query)
            self.speaker.classify.assert_called_once_with(SpeakerInput(query, frozenset(("amy", "bo"))))
            self.speaker.reset_mock()
            self.assertIsNone(self.memory.pending_word)
            self.assertEqual(self.memory.words.entries, {"vreks": Entry("vreks", "thinks", LESSON)})
            claim = Claim("uncertain", "vidlet", "beads", 7, owner, speaker, text)
            self.assertEqual(self.memory.last, ReportDecision(claim, "withheld", tentative=True, possible=True))
            self.assertIn(f"{speaker.title()} thinks the limit for {owner.title()}'s vidlet might be 7 beads.", reply)
            self.assertEqual(self.chat.reply("Why?"), f'I used “{text}” You taught me “{LESSON}”')
            self.assertEqual(self.memory.facts, facts)
        self.chat.reply("reset")
        self.assertFalse(self.memory.words.entries)
        self.assertFalse(self.memory.facts)
        self.owner.classify.return_value = frame()
        self.speaker.classify.return_value = Speaker(0)
        self.chat.reply(FAMILIAR)
        self.speaker.classify.assert_called_once_with(SpeakerInput(request(FAMILIAR), frozenset()))
        self.assertEqual(self.memory.last.status, "withheld")

    def test_reset_discards_unanswered_word_question_before_lesson(self):
        self.chat.reply(ALIAS)
        self.assertEqual(self.memory.pending_word, Pending(ALIAS, 2))
        self.chat.reply("reset")
        self.assertIsNone(self.memory.pending_word)
        self.chat.reply(LESSON)
        self.assertIn("vreks", self.memory.words.entries)
        self.assertIsNone(self.memory.last)
        self.owner.classify.assert_not_called()
        self.speaker.classify.assert_not_called()

    def test_replay_and_subsequent_uses_exclude_the_alias_from_every_role(self):
        p = frame()
        for bad, vote in ((p, None), (p, Speaker(2)), (replace(p, speaker=2), Speaker(0)),
                          (replace(p, name=2), Speaker(0)), (replace(p, owner=2), Speaker(0)),
                          (replace(p, unit=2), Speaker(0)), (replace(p, number=2), Speaker(0))):
            with self.subTest(frame=bad, speaker=vote):
                self.chat.reply("reset")
                self.assertIn("What does", self.chat.reply(ALIAS))
                self.owner.classify.return_value = bad
                self.speaker.classify.return_value = vote
                self.assert_declined(self.chat, LESSON)
                self.assertEqual(self.memory.words.entries, {"vreks": Entry("vreks", "thinks", LESSON)})
                self.assert_declined(self.chat, ALIAS)
