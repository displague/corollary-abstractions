"""Distinguish attitude and possibility without changing historical reader semantics."""

from dataclasses import asdict, replace
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(ROOT))
from dialogue import Chat
from owned import Reading, ReportDecision, ReportReading, request
from reader_registry import Registry


def report(tentative=False, possible=False, reverse=False):
    owner, speaker = ("Amy", "Bo") if not reverse else ("Bo", "Amy")
    verb = "thinks" if tentative else "says"
    text = f"{owner}'s vidlet {'might' if possible else 'can'} hold 7 beads"
    text = f"{text}, {speaker} {verb}." if reverse else f"{speaker} {verb} {text}."
    act = "uncertain" if tentative or possible else "assert"
    pos = request(text).tokens.index
    reading = ReportReading(act, "individual", "attributed", pos("vidlet"), pos("beads"),
                            pos("7"), pos(owner.lower()), pos(speaker.lower()),
                            tentative=tentative, possible=possible)
    return text, reading


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.model = Mock()
        registry = Registry()
        registry.register("owners", 1, "known", lambda: self.model)
        registry.register("concepts", 1, "unused", lambda: Mock())
        self.chat = Chat(concepts=True, registry=registry)
        self.store = self.chat.concepts
        self.memory = self.store.instances

    def send(self, text, reading):
        self.model.classify.return_value = reading
        return self.chat.reply(text)

    def establish(self):
        for who, amount in (("Amy", 5), ("Bo", 8)):
            self.send(f"{who}'s vidlet holds {amount} beads.",
                      Reading("assert", "individual", "direct", 3, 6, 5, 0))
        self.assertEqual(len(self.memory.facts), 2)

    def test_four_meanings_with_same_positions_do_not_teach(self):
        for known in (False, True):
            if known:
                self.establish()
            before = dict(self.memory.facts)
            for reverse in (True, False):
                replies, meanings = set(), set()
                for tent, poss in product((False, True), repeat=2):
                    text, p = report(tent, poss, reverse)
                    reply = self.send(text, p)
                    d = self.memory.last
                    self.assertIsInstance(d, ReportDecision)
                    self.assertEqual((d.tentative, d.possible, d.status), (tent, poss, "withheld"))
                    self.assertEqual((d.claim.owner, d.claim.speaker),
                                     ("bo", "amy") if reverse else ("amy", "bo"))
                    self.assertEqual(d.claim.text, text)
                    self.assertIn("thinks" if tent else "said", reply)
                    self.assertIn("might be" if poss else " is ", reply)
                    replies.add(reply)
                    meanings.add((d.tentative, d.possible))
                    self.assertIn(text, self.chat.reply("Why?"))
                    self.assertEqual(self.memory.facts, before)
                    self.assertFalse(self.store.records)
                self.assertEqual((len(replies), len(meanings)), (4, 4))

    def test_coarse_serialization_has_no_new_fields(self):
        outputs = set()
        for tent, poss in product((False, True), repeat=2):
            text, p = report(tent, poss)
            fields = asdict(p)
            del fields["tentative"], fields["possible"]
            outputs.add(self.send(text, Reading(**fields)))
            self.assertEqual(set(asdict(self.memory.last)), {"claim", "status", "value", "evidence"})
        self.assertEqual(len(outputs), 2)

    def test_malformed_or_inconsistent_fields_cannot_fall_through(self):
        text, p = report()
        for edits in (dict(source="direct", speaker=-1), dict(scope="class", owner=-1),
                      dict(tentative=1), dict(possible=None), dict(act="deny"),
                      dict(act="ask"), dict(act="correct"), dict(act="uncertain"),
                      dict(possible=True), dict(speaker=p.owner), dict(speaker=-1)):
            self.send(text, replace(p, **edits))
            self.assertIsNone(self.memory.last)
            self.assertFalse(self.memory.facts)
            self.assertFalse(self.store.records)

    def test_direct_edit_cites_actual_evidence_and_resets(self):
        self.establish()
        self.send(*report(True, True))
        edit = "Actually Amy's vidlet holds 9 beads."
        self.send(edit, Reading("correct", "individual", "direct", 4, 7, 6, 1))
        for owner, n in (("Bo", 8), ("Amy", 9)):
            reply = self.send(f"How many beads fit in {owner}'s vidlet?",
                              Reading("ask", "individual", "direct", 8, 2, owner=5))
            self.assertIn(f"{n} beads", reply)
        self.assertIn(edit, self.chat.reply("Why?"))
        self.chat.reply("reset")
        self.assertFalse(self.chat.concepts.instances.facts)
        self.assertIsNone(self.chat.concepts.instances.last)

    @unittest.skipUnless(find_spec("torch"), "optional panel")
    def test_split_meanings_do_not_form_a_majority(self):
        from owner_reader import Panel
        readers = [Mock() for _ in range(3)]
        for m, flags in zip(readers, ((True, False), (False, True), (True, True)), strict=True):
            m.classify.return_value = report(*flags)[1]
        self.assertIsNone(Panel(readers).classify(None))
