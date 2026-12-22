"""Supplied gap, lesson and owner readings for ADR 0055. No checkpoints required."""

from dataclasses import asdict, replace
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import Claim, Reading, ReportDecision, ReportReading, request
from reader_registry import Registry
from report_vocabulary import Entry, Gap, Lesson, Pending


def report(word="vreks", *, reverse=False, tentative=False, possible=False):
    aux = "might" if possible else "can"
    owner, speaker = ("Bo", "Amy") if reverse else ("Amy", "Bo")
    fact = f"{owner}'s vidlet {aux} hold 7 beads"
    text = f"{fact}, {speaker} {word}." if reverse else f"{speaker} {word} {fact}."
    pos = request(text).tokens.index
    act = "uncertain" if tentative or possible else "assert"
    reading = ReportReading(act, "individual", "attributed", pos("vidlet"), pos("beads"),
                            pos("7"), pos(owner.lower()), pos(speaker.lower()),
                            tentative=tentative, possible=possible)
    return text, reading


class ReportQuestions(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        for endpoint in ("socket.socket.connect", "local_dialogue.request"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        familiar = frozenset(("says", "thinks", "can", "might", "hold", "holds"))
        self.owner = Mock()
        self.teacher = Mock(familiar=familiar)
        self.gap = Mock(familiar=familiar)
        self.backup = Mock()
        self.registry = Registry()
        for name, reader in (("owners", self.owner), ("report_vocabulary", self.teacher),
                             ("concepts", self.backup), ("relations", Mock()),
                             ("objects", Mock()), ("claims", Mock())):
            reader.classify.return_value = None
            self.registry.register(name, 1, "supplied", lambda r=reader: r)
        self.teacher.classify.return_value = Lesson("other")
        self.gap.classify.return_value = None
        self.registry.register("report_gap", 1, "supplied", lambda: self.gap)
        self.chat = Chat(lessons=True, registry=self.registry)

    @property
    def memory(self):
        return self.chat.concepts.instances

    def establish(self):
        self.gap.classify.return_value = None
        self.owner.classify.return_value = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        for who, amount in (("Amy", 5), ("Bo", 8)):
            self.chat.reply(f"{who}'s vidlet holds {amount} beads.")
        self.assertEqual(len(self.memory.facts), 2)
        return self.memory.facts.copy()

    def ask_word(self, text, word="vreks"):
        index = request(text).tokens.index(word)
        self.gap.classify.return_value = Gap(index)
        self.owner.reset_mock()
        reply = self.chat.reply(text)
        self.assertIn(word, reply.casefold())
        self.assertIn("?", reply)
        self.owner.classify.assert_not_called()
        self.assertIsNone(self.memory.last)
        self.assertEqual(self.memory.pending_word, Pending(text, index))
        self.assertEqual(asdict(self.memory.pending_word), dict(text=text, index=index))

    def teach(self, text, reading):
        self.teacher.classify.return_value = Lesson("teach", 0, 2)
        self.owner.classify.return_value = reading
        return self.chat.reply(text)

    def recall(self, owner, amount):
        self.teacher.classify.return_value = Lesson("other")
        self.owner.classify.return_value = Reading("ask", "individual", "direct", 8, 2, owner=5)
        reply = self.chat.reply(f"How many beads fit in {owner}'s vidlet?")
        self.assertIn(f"{amount} beads", reply)
        self.assertEqual(self.memory.last.evidence, f"{owner}'s vidlet holds {amount} beads.")

    def test_replay_cites_both_turns_and_keeps_facts_in_both_orders_and_meanings(self):
        for reverse, tentative, possible in product((False, True), repeat=3):
            with self.subTest(reverse=reverse, tentative=tentative, possible=possible):
                self.chat.reply("reset")
                before = self.establish()
                text, reading = report(reverse=reverse, tentative=tentative, possible=possible)
                self.ask_word(text)
                self.assertFalse(self.memory.words.entries)
                self.assertEqual(self.memory.facts, before)
                pending = self.memory.pending_word
                self.gap.reset_mock()
                self.recall("Bo", 8)
                self.assertEqual(self.memory.pending_word, pending)
                meaning = "thinks" if tentative else "says"
                lesson = f"Vreks means {meaning}."
                self.owner.reset_mock()
                reply = self.teach(lesson, reading)
                self.owner.classify.assert_called_once_with(request(text.replace("vreks", meaning)))
                self.assertIsNone(self.memory.pending_word)
                self.assertEqual(self.memory.words.entries, {"vreks": Entry("vreks", meaning, lesson)})
                speaker, owner = ("Amy", "Bo") if reverse else ("Bo", "Amy")
                claim = Claim(reading.act, "vidlet", "beads", 7, owner.lower(), speaker.lower(), text)
                self.assertEqual(self.memory.last, ReportDecision(claim, "withheld",
                                                                  tentative=tentative, possible=possible))
                self.assertIn("vreks", reply.casefold())
                self.assertIn(meaning, reply)
                verb, modal = ("thinks" if tentative else "said"), ("might be" if possible else "is")
                self.assertIn(f"{speaker} {verb} the limit for {owner}'s vidlet {modal} 7 beads.", reply)
                basis = self.chat.reply("Why?")
                self.assertIn(text, basis)
                self.assertIn(lesson, basis)
                other, self.owner.classify.return_value = report(
                    reverse=not reverse, tentative=tentative, possible=possible)
                self.chat.reply(other)
                self.assertEqual(self.memory.last.claim.text, other)
                self.assertEqual(self.memory.last.claim.speaker, owner.lower())
                self.recall("Amy", 5)
                self.recall("Bo", 8)
                self.owner.classify.return_value = Reading("ask", "class", "direct", 6, 2)
                self.chat.reply("How many beads fit in a vidlet?")
                self.assertEqual(self.memory.last.status, "unknown")
                self.assertEqual(self.memory.facts, before)
                self.assertFalse(self.chat.concepts.records)
                self.gap.classify.assert_not_called()

    def test_unendorsed_or_rejected_lessons_do_not_resolve_or_erase_a_question(self):
        text, reading = report()
        for reply, proposal in (("Does vreks mean says?", Lesson("question")),
                                ("Vreks does not mean says.", Lesson("deny")),
                                ("Maybe vreks means says.", Lesson("uncertain")),
                                ("Bo says vreks means says.", Lesson("report")),
                                ("I won't explain.", Lesson("other")),
                                ("Vreks means says.", Lesson("teach", 0, 0)),
                                ("Vreks means zleps.", Lesson("teach", 0, 2))):
            with self.subTest(reply=reply):
                self.chat.reply("reset")
                self.ask_word(text)
                self.teacher.classify.return_value = proposal
                self.chat.reply(reply)
                self.assertIsNone(self.memory.last)
                self.assertEqual(self.memory.pending_word, Pending(text, 1))
                self.assertFalse(self.memory.words.entries)
                self.assertFalse(self.memory.facts)
                self.assertFalse(self.chat.concepts.records)
                self.teach("Vreks means says.", reading)
                self.assertEqual(self.memory.last.claim.text, text)

    def test_latest_gap_replaces_only_the_pending_question_and_is_session_local(self):
        first, _ = report()
        second, reading = report("zleps", reverse=True)
        self.ask_word(first)
        self.ask_word(second, "zleps")
        pending = self.memory.pending_word
        self.teach("Vreks means says.", reading)
        self.assertEqual(self.memory.pending_word, pending)
        self.assertIsNone(self.memory.last)
        self.owner.classify.assert_not_called()
        self.assertIsNone(Chat(lessons=True, registry=self.registry).concepts.instances.pending_word)
        self.teach("Zleps means says.", reading)
        self.assertEqual(self.memory.last.claim.text, second)
        self.assertIsNone(self.memory.pending_word)
        self.ask_word(first.replace("vreks", "nleps"), "nleps")
        self.chat.reply("reset")
        self.assertIsNone(self.memory.pending_word)
        self.assertFalse(self.memory.words.entries)
        self.teach("Nleps means says.", reading)
        self.owner.classify.assert_not_called()

    def test_invalid_replay_consumes_the_question_without_any_capacity_action(self):
        text, p = report()
        direct = Reading("assert", "individual", "direct", p.name, p.unit, p.number, p.owner)
        coarse = replace(direct, source="attributed", speaker=p.speaker)
        for bad in (None, "other", direct, replace(direct, act="correct"),
                    replace(direct, scope="class", owner=-1), coarse, replace(p, tentative=True),
                    replace(p, speaker=1), replace(p, name=1), replace(p, owner=1),
                    replace(p, unit=1), replace(p, number=1), replace(p, owner=p.speaker)):
            with self.subTest(bad=bad):
                self.chat.reply("reset")
                before = self.establish() if bad and bad != direct else {}
                self.ask_word(text)
                self.teach("Vreks means says.", bad)
                self.assertIsNone(self.memory.pending_word)
                self.assertIsNone(self.memory.last)
                self.assertIn("vreks", self.memory.words.entries)
                self.assertEqual(self.memory.facts, before)
                self.assertFalse(self.memory.disputes)
                self.assertFalse(self.chat.concepts.records)
                self.backup.classify.assert_not_called()
                self.owner.reset_mock()
                self.teach("Vreks means says.", p)
                self.owner.classify.assert_not_called()

    def test_a_plural_reserved_during_a_detour_prevents_replay(self):
        text, p = report()
        self.ask_word(text)
        self.teach("Vidlets means thinks.", p)
        self.teach("Vreks means says.", p)
        self.owner.classify.assert_not_called()
        self.assertIsNone(self.memory.pending_word)
        self.assertIsNone(self.memory.last)
        self.assertFalse(self.memory.facts)

    def test_full_vocabulary_cannot_leave_a_pending_question(self):
        text, p = report()
        for i in range(63):
            word = "zorb"+chr(97+i//26)+chr(97+i%26)
            self.memory.words.entries[word] = Entry(word, "says", "synthetic")
        self.ask_word(text)
        self.teach("Zleps means says.", p)
        self.assertIsNone(self.memory.pending_word)
        self.assertTrue(self.memory.words.full)
        self.assertIn("can't learn", self.chat.reply(text))
        self.assertIsNone(self.memory.pending_word)
        self.owner.classify.assert_not_called()
        self.assertFalse(self.memory.facts)

    def test_second_alias_in_the_pending_turn_prevents_ambiguous_replay(self):
        text, p = report()
        self.ask_word(text)
        self.teach("Vidlet means thinks.", p)
        self.assertEqual(self.memory.pending_word, Pending(text, 1))
        self.teach("Vreks means says.", p)
        self.assertEqual(set(self.memory.words.entries), {"vidlet", "vreks"})
        self.assertIsNone(self.memory.pending_word)
        self.assertIsNone(self.memory.last)
        self.owner.classify.assert_not_called()
        self.assertFalse(self.memory.facts)

    def test_unavailable_owner_cannot_trigger_fallback_or_a_retry(self):
        text, _ = report()
        self.ask_word(text)
        self.owner.classify.side_effect = RuntimeError("unavailable")
        self.teach("Vreks means says.", None)
        self.assertIsNone(self.memory.pending_word)
        self.assertIsNone(self.memory.last)
        self.assertFalse(self.memory.facts)
        self.assertFalse(self.chat.concepts.records)
        self.owner.classify.assert_called_once()
        self.backup.classify.assert_not_called()

    def test_only_unique_unclaimed_unknown_words_can_be_pending(self):
        before = self.establish()
        text, _ = report()
        self.owner.classify.return_value = None
        for i in (True, 1.0, -1, 99, 0, 2, 3, 5, 6, 8, 9):
            with self.subTest(index=i):
                self.gap.classify.return_value = Gap(i)
                self.chat.reply(text)
                self.assertIsNone(self.memory.pending_word)
        self.gap.classify.return_value = Gap(1)
        for replacement in ("says", "vreks vreks", "z"*49, "vidlets"):
            self.chat.reply(text.replace("vreks", replacement))
            self.assertIsNone(self.memory.pending_word)
        self.gap.reset_mock()
        self.chat.reply("Bo vreks Amy's vidlet can hold 7 or 8 beads.")
        self.chat.reply("What does vreks mean?")
        self.gap.classify.assert_not_called()
        self.assertEqual(self.memory.facts, before)

    def test_gap_binding_is_inactive_outside_offline_lessons(self):
        other = Chat(concepts=True, registry=self.registry)
        text, self.owner.classify.return_value = report()
        self.gap.classify.return_value = Gap(1)
        other.reply(text)
        self.gap.classify.assert_not_called()
        self.assertEqual(other.concepts.instances.last.claim.text, text)
