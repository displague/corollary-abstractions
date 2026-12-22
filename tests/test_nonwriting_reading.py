"""Synthetic count and hypothetical readings through an offline Chat."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import CheckAssertion, Claim, Decision, NoteReading, Reading, interpret, request
from reader_registry import Registry
from report_vocabulary import Lesson


NOTES = (
    ("contents", "There are four marbles in Maya's vidlet.",
     "I read that as a count of 4 marbles in Maya's vidlet. I haven't changed the capacity."),
    ("assume", "Suppose Maya's vidlet could hold 4 marbles.",
     "I'll treat 4 marbles as a hypothetical limit for Maya's vidlet. I haven't changed the capacity."),
)
SAVED = "Maya's vidlet holds 9 marbles."
ASK = "How many marbles can Maya's vidlet hold?"


def proposal(text, act, kind=Reading, **kwargs):
    turn = request(text)
    pos = turn.tokens.index
    number = turn.quantities[0][0] if turn.quantities else -1
    return kind(act, "individual", "direct", pos("vidlet"), pos("marbles"), number, pos("maya"), **kwargs)


class NonwritingTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        for endpoint in ("socket.socket.connect", "local_dialogue.request"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        self.owner = Mock()
        self.backup = Mock()
        self.backup.classify.side_effect = AssertionError("unexpected fallback")
        teacher = Mock()
        teacher.classify.return_value = Lesson("other")
        registry = Registry()
        for name, reader in (("owners", self.owner), ("report_vocabulary", teacher),
                             ("concepts", self.backup), ("relations", self.backup),
                             ("objects", self.backup), ("claims", self.backup)):
            registry.register(name, 1, "supplied", lambda r=reader: r)
        self.chat = Chat(lessons=True, registry=registry)
        self.mem = self.chat.concepts.instances

    def send(self, text, p):
        self.owner.classify.return_value = p
        reply = self.chat.reply(text)
        self.owner.classify.assert_called_once_with(request(text))
        self.owner.classify.reset_mock()
        return reply

    def state(self):
        return (self.mem.facts.copy(), self.mem.disputes.copy(), self.chat.concepts.records.copy(),
                self.mem.words.entries.copy(), self.mem.pending_word)

    def check_notes(self):
        before = self.state()
        for act, text, reply in NOTES:
            with self.subTest(act=act):
                p = proposal(text, act, NoteReading)
                claim = Claim(act, "vidlet", "marbles", 4, "maya", None, text)
                self.assertEqual(interpret(request(text), p, text), claim)
                self.assertEqual(self.send(text, p), reply)
                self.assertEqual(self.mem.last, Decision(claim, "noted"))
                self.assertEqual(self.state(), before)
                self.assertEqual(self.chat.reply("Why?"), f'I used “{text}”')
                self.assertEqual(self.state(), before)

    def save(self):
        self.send(SAVED, proposal(SAVED, "assert"))
        self.assertEqual(self.mem.last.status, "saved")
        self.assertEqual(self.mem.facts["maya", "vidlet"].amount, 9)

    def test_neither_note_supplies_a_missing_capacity(self):
        self.check_notes()
        self.assertEqual(self.send(ASK, proposal(ASK, "ask")), "I don't know the capacity of Maya's vidlet.")
        self.assertEqual(self.mem.last.status, "unknown")

    def test_saved_limit_and_original_evidence_survive_both_notes(self):
        self.save()
        self.check_notes()
        self.assertEqual(self.send(ASK, proposal(ASK, "ask")), "The capacity of Maya's vidlet is 9 marbles.")
        self.assertEqual(self.chat.reply("Why?"), f'I used “{SAVED}”')

    def test_another_persons_note_uses_the_given_roles_and_never_creates_a_second_fact(self):
        self.save()
        before = self.state()
        for act, text, expected in (
            ("contents", "Pia's folbin now contains 11 beads.", "I read that as a count of 11 beads in Pia's folbin."),
            ("assume", "Imagine 11 beads as the limit for Pia's folbin.",
             "I'll treat 11 beads as a hypothetical limit for Pia's folbin."),
        ):
            pos = request(text).tokens.index
            note = NoteReading(act, "individual", "direct", pos("folbin"), pos("beads"), pos("11"), pos("pia"))
            self.assertEqual(self.send(text, note), expected+" I haven't changed the capacity.")
            self.assertEqual(self.mem.last.claim, Claim(act, "folbin", "beads", 11, "pia", None, text))
            self.assertEqual(self.chat.reply("Why?"), f'I used “{text}”')
            self.assertEqual(self.state(), before)

    def test_notes_neither_resolve_nor_replace_an_open_dispute(self):
        self.save()
        other = "Maya's vidlet holds 6 marbles."
        self.send(other, proposal(other, "assert", CheckAssertion, split=True))
        self.assertEqual(self.mem.disputes["maya", "vidlet"].amount, 6)
        self.check_notes()
        self.send(ASK, proposal(ASK, "ask"))
        self.assertEqual(self.mem.last.status, "clarify")
        self.assertEqual((self.mem.last.original.text, self.mem.last.alternative.text), (SAVED, other))

    def reject(self, text, p):
        with self.subTest(text=text, proposal=p):
            before = self.state()
            self.assertIsNone(interpret(request(text), p, text))
            self.send(text, p)
            self.assertIsNone(self.mem.last)
            self.assertEqual(self.state(), before)

    def test_note_acts_and_ordinary_acts_cannot_cross_the_type_boundary(self):
        class OtherNote(NoteReading):
            pass

        self.save()
        for act, text, _ in NOTES:
            self.reject(text, proposal(text, act))
            self.reject(text, proposal(text, act, OtherNote))
        for act in ("assert", "correct", "deny", "uncertain", "unresolved"):
            self.reject(NOTES[0][1], proposal(NOTES[0][1], act, NoteReading))
        self.reject(ASK, proposal(ASK, "ask", NoteReading))

    def test_notes_require_direct_individual_roles_and_one_positive_quantity(self):
        text = "Bo counted 4 marbles in Maya's vidlet."
        for act, _, _ in NOTES:
            p = proposal(text, act, NoteReading)
            for bad in (replace(p, scope="class", owner=-1), replace(p, owner=-1),
                        replace(p, source="attributed", speaker=0), replace(p, speaker=0),
                        replace(p, speaker=-1.0), replace(p, name=p.owner), replace(p, owner=False),
                        replace(p, number=-1), replace(p, number=0), replace(p, unit=100),
                        replace(p, unit=1), replace(p, owner=request(text).tokens.index("'"))):
                self.reject(text, bad)
            for bad_text in (ASK, text.replace("4", "0"), text.replace("4", "4 or 5")):
                self.reject(bad_text, proposal(bad_text, act, NoteReading))
