"""Synthetic votes and offline checks for the individual capacity veto."""

from dataclasses import replace
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Proposal
from dialogue import Chat
from owned import CheckAssertion, OpenReport, Reading, ReportReading, request
from reader_registry import Registry


FACT = "Amy's vidlet holds 5 beads."
WRITE = Reading("assert", "individual", "direct", 3, 6, 5, 0)


@unittest.skipUnless(find_spec("torch"), "optional capacity readers")
class WriteCheckTests(unittest.TestCase):
    def setUp(self):
        from focus_reader import Focus
        from write_check import WriteCheck
        self.Focus = Focus
        self.check = WriteCheck
        self.turn = request(FACT)
        self.owner = Mock()
        self.owner.classify.return_value = WRITE
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))

    def test_only_a_strict_majority_can_pass_the_unchanged_proposal(self):
        from limit_reader import KINDS
        panels = [(), *((kind,) for kind in KINDS),
                  *product(("capacity", "observed"), repeat=3),
                  ("capacity", "report", "deny")]
        for act, focused, kinds in product(("assert", "correct"), (False, True), panels):
            with self.subTest(act=act, focused=focused, votes=kinds):
                proposal = replace(WRITE, act=act)
                self.owner.classify.return_value = proposal
                self.owner.reset_mock()
                voters = tuple(Mock() for _ in kinds)
                for i, (voter, kind) in enumerate(zip(voters, kinds, strict=True)):
                    # Different spans must not crop the request or change any addresses.
                    voter.predict.return_value = self.Focus(kind, i, 7) if focused else kind
                result = self.check(self.owner, voters).classify(self.turn)
                self.assertIs(result, proposal if kinds.count("capacity") >= len(kinds)//2+1 else None)
                self.owner.classify.assert_called_once_with(self.turn)
                for voter in voters:
                    voter.predict.assert_called_once_with(self.turn)

    def test_invalid_or_failed_vote_blocks_even_two_approvals(self):
        class Label(str):
            pass

        bad = (None, True, 1, "other", "Capacity", Label("capacity"), Mock(kind="capacity"),
               self.Focus(None, 0, 7), self.Focus("other", 0, 7), self.Focus(True, 0, 7),
               RuntimeError("unavailable"), ValueError("nonfinite scores"))
        for mode, value in product(("both", "assertions", "observations"), bad):
            with self.subTest(mode=mode, value=value):
                voters = tuple(Mock() for _ in range(3))
                voters[0].predict.return_value = "capacity"
                voters[1].predict.return_value = self.Focus("capacity", 0, 7)
                if isinstance(value, Exception):
                    voters[2].predict.side_effect = value
                else:
                    voters[2].predict.return_value = value
                self.assertIsNone(self.check(self.owner, voters, mode=mode).classify(self.turn))

    def test_capacity_confirmation_and_observation_veto_disagree_on_other_votes(self):
        # The two decisions are independent even on a three-way split.
        cases = (
            ((), False, False),
            (("capacity",), True, True),
            (("observed",), False, False),
            (("deny",), False, True),
            (("observed", "report", "observed"), False, False),
            (("capacity", "observed", "capacity"), True, True),
            (("observed", "deny", "hypothetical"), False, True),
            (("report", "report", "capacity"), False, True),
        )
        for labels, confirm, admit in cases:
            voters = tuple(Mock() for _ in labels)
            for voter, label in zip(voters, labels, strict=True):
                voter.predict.return_value = label
            for mode, allowed in (("both", confirm), ("assertions", confirm), ("observations", admit)):
                with self.subTest(mode=mode, labels=labels):
                    proposal = self.check(self.owner, voters, mode=mode).classify(self.turn)
                    self.assertIs(proposal, WRITE if allowed else None)
        with self.assertRaises(ValueError):
            self.check(self.owner, (), mode="unknown")

    def test_other_proposals_do_not_consult_voters(self):
        voter = Mock()
        voter.predict.side_effect = AssertionError("should bypass voters")
        report = ReportReading("assert", "individual", "attributed", 5, 8, 7, 2, 0,
                               tentative=False, possible=False)
        proposals = (None, "other", replace(WRITE, scope="class", owner=-1),
                     replace(WRITE, source="attributed", speaker=1),
                     replace(WRITE, act="ask", number=-1), replace(WRITE, act="deny"),
                     replace(WRITE, act="uncertain"), CheckAssertion(**vars(WRITE), split=True),
                     report, OpenReport(**dict(vars(report), speaker=-1)))
        for mode, proposal in product(("both", "assertions", "observations"), proposals):
            with self.subTest(mode=mode, proposal=proposal):
                reader = self.check(self.owner, (voter,), mode=mode)
                self.owner.classify.return_value = proposal
                self.assertIs(reader.classify(self.turn), proposal)
        voter.predict.assert_not_called()

    def chat(self, voters, *, mode="both"):
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        for endpoint in ("socket.socket.connect", "local_dialogue.request"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        registry = Registry()
        self.backup, self.objects = Mock(), Mock()
        self.backup.classify.return_value = Proposal("define", WRITE.name, WRITE.unit, WRITE.number)
        self.objects.classify.return_value = None
        for name, reader in (("owners", self.check(self.owner, voters, mode=mode)), ("concepts", self.backup),
                             ("objects", self.objects), ("relations", Mock()), ("claims", Mock()),
                             ("report_vocabulary", Mock())):
            registry.register(name, 1, "supplied", lambda r=reader: r)
        return Chat(lessons=True, registry=registry)

    def test_a_veto_cannot_fall_through_to_a_working_definition_reader(self):
        chat = self.chat(())
        store = chat.concepts
        chat.reply(FACT)
        self.owner.classify.assert_called_once_with(self.turn)
        self.assertIsNone(store.instances.last)
        self.assertEqual(store.instances.facts, {})
        self.assertEqual(store.records, {})
        self.objects.classify.assert_not_called()
        self.backup.classify.assert_not_called()
        # The very same message can reach the supplied fallback on an ordinary pass.
        self.owner.classify.return_value = "other"
        chat.reply(FACT)
        self.backup.classify.assert_called_once()
        self.assertEqual(store.records["vidlet"].capacity, 5)

    def test_vetoed_correction_preserves_value_and_source_until_approved(self):
        voter = Mock()
        chat = self.chat((voter,))
        memory = chat.concepts.instances
        voter.predict.return_value = "capacity"
        chat.reply(FACT)
        self.assertEqual(memory.last.status, "saved")
        before = memory.facts.copy()
        edit = FACT.replace("5", "8")
        question = "How many beads can Amy's vidlet hold?"
        for label, value, source in (("observed", 5, FACT), ("capacity", 8, edit)):
            self.owner.classify.return_value = replace(WRITE, act="correct")
            voter.predict.return_value = label
            chat.reply(edit)
            if label == "observed":
                self.assertIsNone(memory.last)
                self.assertEqual(memory.facts, before)
            self.owner.classify.return_value = Reading("ask", "individual", "direct", 7, 2, owner=4)
            self.assertEqual(chat.reply(question), f"The capacity of Amy's vidlet is {value} beads.")
            self.assertEqual(chat.reply("Why?"), f'I used “{source}”')
            self.assertFalse(memory.disputes)
            self.assertFalse(chat.concepts.records)
        self.assertEqual(voter.predict.call_count, 3)
        self.backup.classify.assert_not_called()

    def test_unchecked_corrections_still_require_matching_owner_object_and_unit(self):
        for mode in ("assertions", "observations"):
            with self.subTest(mode=mode):
                voter = Mock()
                chat = self.chat((voter,), mode=mode)
                memory = chat.concepts.instances
                edit = FACT.replace("5", "8")
                correction = replace(WRITE, act="correct")
                self.owner.classify.return_value = correction
                chat.reply(edit)
                self.assertEqual(memory.last.status, "unknown")
                self.assertFalse(memory.facts)
                voter.predict.assert_not_called()

                self.owner.classify.return_value = WRITE
                voter.predict.return_value = "capacity"
                chat.reply(FACT)
                before = memory.facts.copy()
                self.assertEqual(before["amy", "vidlet"].amount, 5)
                voter.predict.return_value = "observed"
                chat.reply(edit)
                self.assertIsNone(memory.last)
                self.assertEqual(memory.facts, before)
                voter.predict.reset_mock()
                voter.predict.side_effect = AssertionError("a correction consulted the definition reader")
                self.owner.classify.return_value = correction
                for text, status in ((edit.replace("Amy", "Bo"), "unknown"),
                                     (edit.replace("vidlet", "ziv"), "unknown"),
                                     (edit.replace("beads", "coins"), "conflict")):
                    chat.reply(text)
                    self.assertEqual(memory.last.status, status)
                    self.assertEqual(memory.facts, before)

                chat.reply(edit)
                self.assertEqual(memory.last.status, "saved")
                self.owner.classify.return_value = Reading("ask", "individual", "direct", 7, 2, owner=4)
                self.assertEqual(chat.reply("How many beads can Amy's vidlet hold?"),
                                 "The capacity of Amy's vidlet is 8 beads.")
                self.assertEqual(chat.reply("Why?"), f'I used “{edit}”')
                voter.predict.assert_not_called()
                self.backup.classify.assert_not_called()
                self.assertFalse(chat.concepts.records)
