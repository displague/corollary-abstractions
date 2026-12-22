"""Expect comparison-only input diagnostics, with no extra inference or source read.

Before testing: expect new verb matches, missing names, and multiple domains
for a familiar word to remain distinct. A bad proposal, absent trace, or closed
panel must not claim dictionary use. The first reply line, evidence, recent
history, and all stored facts must match ordinary participant mode. Expect the
real offline Rita example to show both unfamiliar verbs and keep Why unchanged.
"""

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from dialogue import Chat
from owned import request
from reader_registry import Registry
from tests.test_participant_chat import ANSWER, DIRECT, ROLES, TEXT, Reader


class TraceTests(unittest.TestCase):
    def chat(self, participant, compare=True):
        registry = Registry()
        for name in ("concepts", "objects", "relations", "claims", "report_vocabulary"):
            registry.register(name, 1, "stub", Reader)
        registry.register("owners", 1, "stub", lambda: Reader(DIRECT))
        registry.register("participants", 1, "stub", lambda: participant)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return Chat(registry=registry, weights=Path(folder.name) / "absent.pt",
                    participants=True, compare=compare)

    def test_optional_diagnostics_never_enter_the_transcript_or_evidence(self):
        reader = Reader(ROLES)
        reader.wordnet_trace = Mock(return_value="Example comparison")
        chat = self.chat(reader)
        with patch.object(chat, "_preview", return_value="Original preview"):
            self.assertEqual(chat.reply(TEXT), ANSWER+"\nOriginal preview\nExample comparison")
        self.assertEqual(chat.recent, [(TEXT, ANSWER)])
        self.assertEqual(chat.reply("Why?"), f'I used “{TEXT}”')
        reader.classify.assert_called_once_with(request(TEXT))
        reader.wordnet_trace.assert_called_once_with(request(TEXT))
        self.assertFalse(chat.concepts.instances.facts or chat.concepts.instances.words.entries)

    def test_disabled_rejected_and_deferred_do_not_request_a_trace(self):
        reader = Reader(ROLES)
        reader.wordnet_trace = Mock(side_effect=AssertionError("Unexpected trace"))
        self.assertEqual(self.chat(reader, compare=False).reply(TEXT), ANSWER)
        chat = self.chat(reader)
        reader.classify.return_value = replace(ROLES, listener=ROLES.owner)
        self.assertIn("couldn't verify", chat.reply(TEXT))
        reader.classify.return_value = None
        chat.reply(TEXT)
        reader.wordnet_trace.assert_not_called()

    def test_missing_or_broken_trace_does_not_replace_a_valid_report(self):
        reader = Reader(ROLES)
        chat = self.chat(reader)
        self.assertEqual(chat.reply(TEXT), ANSWER)
        for error in (RuntimeError, OSError):
            reader.wordnet_trace = Mock(side_effect=error)
            self.assertEqual(chat.reply(TEXT), ANSWER)

    @unittest.skipUnless(find_spec("torch"), "Optional participant reader")
    def test_only_matching_external_inputs_supply_domain_information(self):
        import participant_reader as r

        def flags(*names):
            return tuple(int(key in names) for key in r.lexicon.DOMAINS)

        models = [Reader(ROLES) for _ in r.SEEDS]
        for model in models:
            model.vocab = {"that": 3, "s": 4, "holds": 5}
            model.domains = {"told": flags("verb.communication"),
                             "holds": flags("verb.contact", "verb.stative")}
        panel = r.Panel(models, wordnet=True)
        chat = self.chat(panel)
        with patch.object(r.lexicon, "load", side_effect=AssertionError("Reopened archive")):
            result = chat.reply(TEXT)
        self.assertEqual(result.splitlines(), [
            ANSWER,
            "Open English WordNet 2025 · Possible verb categories by spelling. No sense selected.",
            "Outside the reader's vocabulary · told (communication)",
            "Outside the vocabulary with no verb match · Uma, Vik, Wyn, tub, rods",
            "In the reader's vocabulary · holds (contact, stative)",
        ])
        for model in models:
            model.classify.assert_called_once_with(request(TEXT))
        self.assertEqual(self.chat(r.Panel(models)).reply(TEXT), ANSWER)
        models[-1].domains.pop("holds")
        self.assertEqual(chat.reply(TEXT), ANSWER)

    @unittest.skipUnless(find_spec("torch"), "Optional participant reader")
    def test_truncation_is_explicit_and_repeated_spellings_are_grouped(self):
        import participant_reader as r

        model = Reader()
        model.vocab = {}
        model.domains = {"echo": (1,)*r.lexicon.WIDTH}
        panel = r.Panel([model]*3, wordnet=True)
        text = "Echo echo echo Ada Bea Cee Dee Eve Fay Gia Hal Ida Joe 3."
        trace = panel.wordnet_trace(request(text))
        self.assertEqual(trace.lower().count("echo"), 1)
        self.assertIn("(+11 more)", trace)
        self.assertIn("Hal (+2 more)", trace)
        self.assertNotIn("Joe", trace)
        model.classify.assert_not_called()
