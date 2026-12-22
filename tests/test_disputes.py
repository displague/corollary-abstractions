"""Symbolic dispute lifecycle with supplied word addresses. No checkpoints."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import CheckAssertion, Clarification, Reading, ReportReading
from reader_registry import Registry


class DisputedFacts(unittest.TestCase):
    def setUp(self):
        self.reader = Mock()
        registry = Registry()
        registry.register("owners", 1, "provided", lambda: self.reader)
        self.registry = registry
        self.chat = Chat(concepts=True, registry=registry)
        self.mem = self.chat.concepts.instances
        self.direct = CheckAssertion("assert", "individual", "direct", 3, 6, 5, 0, split=False)
        self.correction = Reading("correct", "individual", "direct", 4, 7, 6, 1)
        self.ask = Reading("ask", "individual", "direct", 8, 2, owner=5)
        self.old = "Amy's vidlet holds 5 beads."
        self.challenge = "Amy's vidlet holds 9 beads."
        self.question = "How many beads fit in Amy's vidlet?"
        self.key = "amy", "vidlet"
        self.send(self.old, self.direct)
        self.send("Bo's vidlet holds 8 beads.", self.direct)
        self.before = self.mem.facts.copy()

    def send(self, text, p):
        self.reader.classify.return_value = p
        return self.chat.reply(text)

    def check_open(self):
        self.assertEqual(self.before, self.mem.facts)
        self.assertEqual(set(self.mem.disputes), {self.key})
        self.assertIsInstance(self.mem.last, Clarification)
        self.assertIsNone(self.mem.last.value)
        self.assertEqual(self.mem.last.original, self.before[self.key])
        self.assertEqual(self.mem.last.alternative, self.mem.disputes[self.key])

    def test_uncertainty_scoped_and_explained_until_direct_correction(self):
        self.assertIn("5 or 9 beads?", self.send(self.challenge, self.direct))
        self.check_open()
        self.assertIn("8 beads", self.send("How many beads fit in Bo's vidlet?", self.ask))
        self.send("How many beads fit in a vidlet?", Reading("ask", "class", "direct", 6, 2))
        self.assertEqual(self.mem.last.status, "unknown")
        for _ in range(2):
            self.assertIn("5 or 9 beads?", self.send(self.question, self.ask))
            self.check_open()
            evidence = self.chat.reply("Why?")
            self.assertIn(self.old, evidence)
            self.assertIn(self.challenge, evidence)
        correction = "Actually Amy's vidlet holds 12 beads."
        self.send(correction, self.correction)
        self.assertFalse(self.mem.disputes)
        self.assertIn("12 beads", self.send(self.question, self.ask))
        self.assertEqual(self.mem.last.evidence, correction)
        self.assertEqual(self.mem.facts["bo", "vidlet"], self.before["bo", "vidlet"])

    def test_abstention_can_never_create_a_fact(self):
        split = replace(self.direct, split=True)
        for text in ("Kit's vidlet holds 2 beads.", self.old, "Amy's vidlet holds 6 coins."):
            self.send(text, split)
            self.assertEqual(self.mem.last.status, "withheld")
            self.assertFalse(self.mem.disputes)
            self.assertEqual(self.before, self.mem.facts)
        self.send(self.challenge, split)
        self.check_open()
        self.assertEqual(self.mem.last.claim.act, "unresolved")
        self.send(self.old, self.direct)
        self.check_open()
        original = "Actually Amy's vidlet holds 5 beads."
        self.send(original, self.correction)
        self.assertFalse(self.mem.disputes)
        self.assertIn("5 beads", self.send(self.question, self.ask))
        self.assertEqual(self.mem.last.evidence, original)

    def test_challenge_never_settled_by_a_nonendorsed_claim_or_other_key(self):
        self.send(self.challenge, self.direct)
        dispute = self.mem.disputes.copy()
        for act, verb in (("uncertain", "might hold"), ("deny", "cannot hold")):
            self.send(f"Amy's vidlet {verb} 9 beads.",
                      Reading(act, "individual", "direct", 3, 7, 6, owner=0))
            self.assertEqual(self.mem.last.status, "withheld")
        for owner, speaker in (("Amy", "Bo"), ("Bo", "Amy")):
            self.send(f"{speaker} thinks {owner}'s vidlet might hold 9 beads.",
                      ReportReading("uncertain", "individual", "attributed", 5, 9, 8, 2, 0,
                                    tentative=True, possible=True))
            self.assertEqual(self.mem.last.status, "withheld")
            self.assertEqual(self.mem.last.claim.speaker, speaker.lower())
        self.send("Actually Amy's vidlet holds 7 coins.", self.correction)
        self.assertEqual(self.mem.last.status, "conflict")
        self.assertEqual(self.before, self.mem.facts)
        self.send("Bo's vidlet holds 10 beads.", self.direct)
        self.assertEqual(len(self.mem.disputes), 2)
        self.send("Actually Bo's vidlet holds 10 beads.", self.correction)
        self.assertEqual(self.mem.disputes, dispute)
        self.assertEqual(self.mem.facts[self.key], self.before[self.key])

    def test_latest_distinct_alternative_is_a_proposal_only(self):
        self.send(self.challenge, self.direct)
        newest = "Amy's vidlet holds 12 beads."
        self.send(newest, self.direct)
        self.assertIn("5 or 12 beads?", self.send(self.question, self.ask))
        self.check_open()
        evidence = self.chat.reply("Why?")
        self.assertIn(newest, evidence)
        self.assertNotIn(self.challenge, evidence)
        other = Chat(concepts=True, registry=self.registry)
        self.assertFalse(other.concepts.instances.disputes)
        self.chat.reply("reset")
        self.assertFalse(self.chat.concepts.instances.facts)
        self.assertFalse(self.chat.concepts.instances.disputes)

    def test_invalid_readings_never_open_or_resolve(self):
        for change in (dict(split=1), dict(act="correct"), dict(owner=3), dict(number=0),
                       dict(source="attributed"), dict(scope="class"), dict(name=True)):
            self.send(self.challenge, replace(self.direct, **change))
            self.assertIsNone(self.mem.last)
            self.assertFalse(self.mem.disputes)
            self.assertEqual(self.mem.facts, self.before)
        self.send("Actually Kit's vidlet holds 9 beads.", self.correction)
        self.assertEqual(self.mem.last.status, "unknown")
        self.assertEqual(self.mem.facts, self.before)

    def test_previous_reading_contract_remains_available(self):
        previous = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        self.send(self.challenge, previous)
        self.assertFalse(self.mem.disputes)
        self.assertEqual(self.mem.last.status, "conflict")
        self.assertIn("5 beads", self.send(self.question, self.ask))
