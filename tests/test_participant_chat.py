"""Stub readers only. Expect validated reports to withhold and abstentions to fall through."""

from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import dialogue
import owned
from reader_registry import Registry
from report_vocabulary import Entry
import scale_chat


TEXT = "Uma told Vik that Wyn's tub holds 7 rods."
ROLES = owned.Participants(name=7, unit=10, number=9, owner=4, speaker=0, listener=2)
DIRECT = owned.Reading("assert", "individual", "direct", 7, 10, 9, 4)
ANSWER = ("I read Uma as the speaker and Vik as the listener. I linked 7 rods to Wyn's tub. "
          "I haven't changed the record.")


class Reader:
    def __init__(self, proposal=None):
        self.classify = Mock(return_value=proposal)
        self.familiar = frozenset()
        self.models = [SimpleNamespace(vocab={})]


class ParticipantChatTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.weights = Path(directory.name) / "absent.pt"
        self.registry = Registry()
        for name in ("concepts", "objects", "relations", "claims", "report_vocabulary"):
            self.registry.register(name, 1, "stub", Reader)
        self.owner = Reader(DIRECT)
        self.registry.register("owners", 1, "stub", lambda: self.owner)
        self.reader = Reader(ROLES)

    def chat(self, **options):
        self.registry.register("participants", 1, "stub", lambda: self.reader)
        return dialogue.Chat(registry=self.registry, weights=self.weights, **options)

    def test_withheld_and_source_survive_as_a_response_only(self):
        chat = self.chat(participants=True)
        self.assertTrue(chat.lessons)
        self.assertIn(dialogue.PARTICIPANT_WARNING, chat.welcome())
        self.assertIn("offline", chat.reply("local on"))
        self.assertFalse(chat.local)
        self.assertEqual(chat.reply(TEXT), ANSWER)
        self.reader.classify.assert_called_once_with(owned.request(TEXT))
        self.owner.classify.assert_not_called()
        instances = chat.concepts.instances
        decision = instances.last
        self.assertIsInstance(decision, owned.ParticipantDecision)
        self.assertIsInstance(decision, owned.ReportDecision)
        self.assertEqual((decision.status, decision.listener), ("withheld", "vik"))
        self.assertFalse(decision.tentative or decision.possible)
        self.assertFalse(instances.facts or instances.disputes or instances.words.entries)
        self.assertFalse(chat.concepts.records)
        self.assertEqual(chat.reply("Why?"), f'I used “{TEXT}”')
        chat.reply("reset")
        self.assertIsNot(chat.concepts.instances, instances)
        self.assertEqual(chat.reply(TEXT), ANSWER)

    def test_disabled_keeps_the_original_path(self):
        chat = self.chat(lessons=True)
        self.assertNotIn(dialogue.PARTICIPANT_WARNING, chat.welcome())
        chat.reply(TEXT)
        self.assertEqual(chat.concepts.instances.last.status, "saved")
        self.reader.classify.assert_not_called()

    def test_abstention_preserves_fallback_and_later_report_preserves_fact(self):
        chat = self.chat(participants=True)
        self.reader.classify.return_value = None
        chat.reply(TEXT)
        facts = chat.concepts.instances.facts
        old = facts[("wyn", "tub")]
        self.assertEqual(old.amount, 7)
        self.reader.classify.return_value = ROLES
        self.assertEqual(chat.reply(TEXT.replace("7", "8")), ANSWER.replace("7", "8"))
        self.assertIs(facts[("wyn", "tub")], old)
        self.owner.classify.assert_called_once()

    def test_malformed_proposals_never_reach_a_writer(self):
        instances = owned.Instances(self.owner, participants=self.reader)
        for invalid in (DIRECT, replace(ROLES, owner=True), replace(ROLES, unit=7),
                        replace(ROLES, number=5), replace(ROLES, speaker=-1),
                        *(replace(ROLES, listener=i) for i in (-1, 12, True, 0, 4, 5, 7, 9, 10))):
            with self.subTest(invalid=invalid):
                self.reader.classify.return_value = invalid
                result = instances.reply(TEXT, None, False)
                self.assertIn("haven't changed", result[1])
                self.assertIsNone(instances.last)
        self.reader.classify.return_value = ROLES
        for repeated in ("Uma", "Wyn", "tub", "rods", "A" * 49):
            instances.reply(TEXT.replace("Vik", repeated), None, False)
            self.assertIsNone(instances.last)
        self.assertFalse(instances.facts)
        self.owner.classify.assert_not_called()

    def test_only_one_quantity(self):
        instances = owned.Instances(self.owner, participants=self.reader)
        for text in ("Uma spoke.", "Uma counted 2 and 3."):
            instances.reply(text, None, False)
        self.reader.classify.assert_not_called()

    def test_word_lessons_and_conflicts_take_precedence(self):
        chat = self.chat(participants=True)
        entries = chat.concepts.instances.words.entries
        entries["told"] = Entry("told", "reported", "Told means reported.")
        self.owner.classify.return_value = owned.ReportReading(
            "assert", "individual", "attributed", 7, 10, 9, 4, 0, tentative=False, possible=False
        )
        self.assertIn("Uma said", chat.reply(TEXT))
        self.assertIn("Told means reported.", chat.reply("Why?"))
        entries["that"] = Entry("that", "when", "That means when.")
        self.assertIn("couldn't separate", chat.reply(TEXT))
        entries.clear()
        entries["tolds"] = Entry("tolds", "reported", "Tolds means reported.")
        self.assertIn("different name", chat.reply(TEXT))
        self.reader.classify.assert_not_called()

    def test_missing_or_broken_reader_rejected_only_on_opt_in(self):
        for broken in (False, True):
            if broken:
                self.registry.register("participants", 1, "broken", lambda: None)
            with self.assertRaisesRegex(ValueError, "participant reader"):
                dialogue.Chat(registry=self.registry, participants=True, weights=self.weights)
            dialogue.Chat(registry=self.registry, lessons=True, weights=self.weights)

    def test_default_registry_registers_only_when_enabled(self):
        def register(registry, directory):
            registry.register("participants", 1, "stub", lambda: self.reader)

        participant = Mock(register=Mock(side_effect=register))
        stubs = {"participant_reader": participant, "scope_reader": Mock(), "lesson_reader": Mock()}
        with patch.dict(sys.modules, stubs), patch.object(dialogue, "rate_registry", return_value=self.registry):
            dialogue.Chat(weights=self.weights)
            participant.register.assert_not_called()
            chat = dialogue.Chat(weights=self.weights, participants=True)
            participant.register.assert_called_once_with(self.registry, self.weights.parent)
            self.assertEqual(chat.reply(TEXT), ANSWER)

    def test_incompatible_modes(self):
        for option in ("assist", "local"):
            with self.assertRaisesRegex(ValueError, "offline"):
                dialogue.Chat(participants=True, **{option: True})
        for flags in (["--assist"], ["--local"], ["--legacy"], ["--checkpoint", "missing.pt"]):
            args = ["scale_chat", "--participants", *flags]
            with patch.object(sys, "argv", args), redirect_stderr(StringIO()) as errors:
                with self.assertRaises(SystemExit) as exc:
                    scale_chat.main()
            self.assertEqual(exc.exception.code, 2)
            self.assertIn("--participants cannot", errors.getvalue())

    def test_batch_cli_warns_and_enables_reader(self):
        args = ["scale_chat", "--participants", TEXT]
        chat = self.chat(participants=True)
        with (patch.object(sys, "argv", args), patch.dict(sys.modules, {"torch": Mock()}),
              patch.object(dialogue, "Chat", return_value=chat) as constructor,
              redirect_stderr(StringIO()) as errors, redirect_stdout(StringIO()) as output):
            scale_chat.main()
        self.assertTrue(constructor.call_args.kwargs["participants"])
        self.assertIn(dialogue.PARTICIPANT_WARNING, errors.getvalue())
        self.assertIn(ANSWER, output.getvalue())
