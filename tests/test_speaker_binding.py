"""ADR 0058. Exercise the optional speaker pointer through offline, supplied chat."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import Claim, Reading, ReportDecision, ReportReading, Speaker, SpeakerInput, request
from reader_registry import Registry
from report_vocabulary import Gap, Lesson


LESSON = "Vreks means thinks."
REPORT = "Bo quietly vreks Amy's vidlet might hold 7 beads."


def proposal(text, owner, tentative=True, possible=True):
    # The incumbent incorrectly points to the modifier in either order.
    pos = request(text).tokens.index
    act = "uncertain" if tentative or possible else "assert"
    return ReportReading(act, "individual", "attributed", pos("vidlet"), pos("beads"),
                         pos("7"), pos(owner), pos("quietly"), tentative=tentative, possible=possible)


class SpeakerBindingTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        for endpoint in ("socket.socket.connect", "local_dialogue.request"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        self.speaker = Mock()
        self.owner = Mock()
        self.backup = Mock()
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
        self.registry = registry
        self.chat = Chat(lessons=True, registry=registry)

    @property
    def memory(self):
        return self.chat.concepts.instances

    def save(self, person, amount):
        self.owner.classify.return_value = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        self.chat.reply(f"{person}'s vidlet holds {amount} beads.")
        self.assertEqual(self.memory.last.status, "saved")

    def test_only_saved_people_are_supplied_and_reset_clears_them(self):
        self.save("Amy", 5)
        self.save("Cal", 9)
        self.speaker.classify.assert_not_called()
        text = REPORT.replace("vreks", "thinks")
        self.owner.classify.return_value = proposal(text, "amy")
        self.speaker.classify.return_value = Speaker(0)
        for names in (frozenset(("amy", "cal")), frozenset()):
            before = self.memory.facts.copy()
            reply = self.chat.reply(text)
            self.speaker.classify.assert_called_once_with(SpeakerInput(request(text), names))
            self.assertIsInstance(self.speaker.classify.call_args.args[0].people, frozenset)
            self.assertIn("Bo thinks the limit for Amy's vidlet might be 7 beads.", reply)
            claim = Claim("uncertain", "vidlet", "beads", 7, "amy", "bo", text)
            self.assertEqual(self.memory.last, ReportDecision(claim, "withheld",
                                                               tentative=True, possible=True))
            self.assertEqual(self.memory.facts, before)
            self.assertEqual(self.chat.reply("Why?"), f'I used “{text}”')
            self.chat.reply("reset")
            self.speaker.reset_mock()

    def test_replay_and_reverse_use_current_people_and_substitution_but_cite_originals(self):
        self.save("Amy", 5)
        self.assertIn("What does", self.chat.reply(REPORT))
        self.save("Bo", 8)
        self.speaker.classify.assert_not_called()
        before = self.memory.facts.copy()
        reverse = "Bo's vidlet can hold 7 beads, Amy quietly vreks."
        for text, owner, speaker, possible in ((REPORT, "amy", "bo", True),
                                                (reverse, "bo", "amy", False)):
            self.owner.classify.return_value = proposal(text, owner, possible=possible)
            self.speaker.classify.return_value = Speaker(request(text).tokens.index(speaker))
            query = request(text.replace("vreks", "thinks"))
            reply = self.chat.reply(LESSON if text == REPORT else text)
            self.speaker.classify.assert_called_once_with(SpeakerInput(query, frozenset(("amy", "bo"))))
            self.owner.classify.assert_called_with(query)
            self.speaker.reset_mock()
            modal = "might be" if possible else "is"
            self.assertIn(f"{speaker.title()} thinks the limit for {owner.title()}'s vidlet {modal} 7 beads.",
                          reply)
            claim = Claim("uncertain", "vidlet", "beads", 7, owner, speaker, text)
            self.assertEqual(self.memory.last, ReportDecision(claim, "withheld",
                                                               tentative=True, possible=possible))
            self.assertIsNone(self.memory.pending_word)
            self.assertEqual(self.memory.facts, before)
            self.assertEqual(self.chat.reply("Why?"), f'I used “{text}” You taught me “{LESSON}”')

    def test_confirmed_speaker_does_not_authorize_an_assertion(self):
        text = "Bo quietly says Amy's vidlet can hold 7 beads."
        p = proposal(text, "amy", tentative=False, possible=False)
        self.owner.classify.return_value = replace(p, speaker=0)
        self.speaker.classify.return_value = Speaker(0)
        reply = self.chat.reply(text)
        self.speaker.classify.assert_called_once_with(SpeakerInput(request(text), frozenset()))
        self.assertIn("Bo said the limit for Amy's vidlet is 7 beads.", reply)
        claim = Claim("assert", "vidlet", "beads", 7, "amy", "bo", text)
        self.assertEqual(self.memory.last, ReportDecision(claim, "withheld",
                                                           tentative=False, possible=False))
        self.assertFalse(self.memory.facts)
        self.assertFalse(self.chat.concepts.records)

    def assert_declined_twice(self, original, choice, called):
        self.chat.reply("reset")
        self.save("Amy", 5)
        before = self.memory.facts.copy()
        self.assertIn("What does", self.chat.reply(REPORT))
        self.speaker.reset_mock()
        self.owner.classify.return_value = original
        self.speaker.classify.return_value = choice
        for text in (LESSON, REPORT):
            reply = self.chat.reply(text)
            self.assertNotIn("the limit for", reply)
            self.assertIsNone(self.memory.last)
            self.assertIsNone(self.memory.pending_word)
            self.assertEqual(self.memory.facts, before)
            self.assertFalse(self.memory.disputes)
            self.assertFalse(self.chat.concepts.records)
            self.backup.classify.assert_not_called()
            self.assertEqual(self.speaker.classify.call_count, int(called))
            self.speaker.reset_mock()

    def test_abstention_malformed_or_occupied_addresses_decline_without_fallback(self):
        p = proposal(REPORT, "amy")
        for bad in (None, 0, Gap(0), Speaker(True), Speaker(False), Speaker(0.0), Speaker("0"),
                    Speaker(-1), Speaker(100), Speaker(2), Speaker(p.owner), Speaker(p.name),
                    Speaker(p.unit), Speaker(p.number), Speaker(request(REPORT).tokens.index("'"))):
            with self.subTest(choice=bad):
                self.assert_declined_twice(p, bad, called=True)
        self.speaker.classify.side_effect = RuntimeError("unavailable")
        self.assert_declined_twice(p, None, called=True)

    def test_refinement_cannot_repair_an_invalid_original_or_a_role_pointing_at_an_alias(self):
        p = proposal(REPORT, "amy")
        for bad in (None, replace(p, act="assert"), replace(p, source="direct"),
                    replace(p, speaker=p.owner), replace(p, speaker=False), replace(p, speaker=100),
                    replace(p, speaker=2), replace(p, owner=2), replace(p, name=2),
                    replace(p, number=2), replace(p, unit=2)):
            with self.subTest(original=bad):
                self.assert_declined_twice(bad, Speaker(0), called=False)

    def test_plain_attributions_and_direct_claims_do_not_request_a_speaker(self):
        self.save("Amy", 5)
        before = self.memory.facts.copy()
        text = REPORT.replace("vreks", "says")
        p = proposal(text, "amy")
        self.owner.classify.return_value = Reading(p.act, p.scope, p.source, p.name, p.unit,
                                                   p.number, p.owner, p.speaker)
        self.chat.reply(text)
        self.assertEqual(self.memory.last.claim.speaker, "quietly")
        self.assertEqual(self.memory.last.status, "withheld")
        self.assertEqual(self.memory.facts, before)
        self.speaker.classify.assert_not_called()

    def test_absent_binding_and_non_lesson_chat_retain_original_speaker(self):
        text = REPORT.replace("vreks", "thinks")
        self.owner.classify.return_value = proposal(text, "amy")
        for chat in (self.unbound, Chat(concepts=True, registry=self.registry)):
            self.assertIn("Quietly thinks", chat.reply(text))
            self.assertEqual(chat.concepts.instances.last.claim.speaker, "quietly")
        self.speaker.classify.assert_not_called()
