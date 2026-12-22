"""Session-local lessons, not new facts or replacements for earlier readers."""

from dataclasses import replace
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(ROOT))
from concepts import Proposal
from dialogue import Chat
from owned import Reading, request
from reader_registry import Registry
from report_vocabulary import Entry, Lesson


class Lessons(unittest.TestCase):
    def setUp(self):
        self.owner = Mock()
        self.reader = Mock(familiar=frozenset(("says", "thinks", "denies", "holds")))
        self.backup = Mock()
        self.backup.classify.return_value = Proposal("define", 1, 4, 3)
        self.registry = Registry()
        for name, model in (("concepts", self.backup), ("owners", self.owner),
                            ("report_vocabulary", self.reader)):
            self.registry.register(name, 1, "supplied", lambda m=model: m)
        self.chat = Chat(concepts=True, registry=self.registry)
        self.mem = self.chat.concepts.instances
        self.lesson = "Vreks means thinks."

    def teach(self, text, first=0, second=2):
        self.reader.classify.return_value = Lesson("teach", first, second)
        return self.chat.reply(text)

    def test_reversed_order_conflicts_no_chaining(self):
        self.teach("Thinks means vreks.")
        before = self.mem.words.entries.copy()
        self.assertEqual(before, {"vreks": Entry("vreks", "thinks", "Thinks means vreks.")})
        for bad in ("Vreks means says.", "Says means thinks.", "Vreks means stors.",
                    "Grol means sloop.", "Vreks means thinks."):
            self.teach(bad)
            self.assertEqual(self.mem.words.entries, before)
        for a, b in ((-1, 2), (0, 0), (2, 0), (0, 7), (True, 2)):
            self.teach("Rouns means says.", a, b)
            self.assertEqual(self.mem.words.entries, before)

    def test_nonadoptions_and_failed_lookup(self):
        for act in ("deny", "question", "report", "uncertain", "bogus"):
            self.reader.classify.return_value = Lesson(act, 0, 2)
            self.chat.reply(self.lesson)
            self.assertFalse(self.mem.words.entries)
        self.reader.familiar = None
        self.teach(self.lesson)
        self.assertFalse(self.mem.words.entries)

    def test_teaching_two_forms_preserves_both_exact_lookups(self):
        self.teach("Vrek means says.")
        self.teach("Vreks means thinks.")
        self.owner.classify.return_value = Reading("assert", "individual", "attributed", 5, 8, 7, 2, 0)
        for verb, meaning in (("vrek", "says"), ("vreks", "thinks")):
            self.owner.reset_mock()
            self.chat.reply(f"Bo {verb} Amy's vidlet holds 7 beads.")
            self.owner.classify.assert_called_once()
            self.assertEqual(self.owner.classify.call_args.args[0].tokens[1], meaning)
            self.assertFalse(self.mem.facts)

    def test_cross_session_isolation_evidence_and_reset(self):
        self.teach(self.lesson)
        other = Chat(concepts=True, registry=self.registry)
        self.assertFalse(other.concepts.instances.words.entries)
        self.owner.classify.return_value = Reading("uncertain", "individual", "attributed", 5, 8, 7, 2, 0)
        text = "Bo vreks Amy's vidlet holds 7 beads."
        self.chat.reply(text)
        self.assertEqual(self.owner.classify.call_args.args[0].tokens[1], "thinks")
        self.assertEqual(self.mem.last.claim.text, text)
        basis = self.chat.reply("Why?")
        self.assertIn(self.lesson, basis)
        self.assertIn(text, basis)
        self.chat.reply("reset")
        self.assertFalse(self.chat.concepts.instances.words.entries)
        self.chat.reply(text)
        self.assertEqual(self.owner.classify.call_args.args[0].tokens[1], "vreks")

    def test_no_alias_driven_write_or_fallback(self):
        self.teach(self.lesson)
        self.reader.classify.return_value = Lesson("other")
        base = Reading("assert", "individual", "attributed", 5, 8, 7, 2, 0)
        for p in (None, "other", replace(base, name=1), replace(base, unit=1),
                  replace(base, speaker=1), replace(base, owner=1), replace(base, number=1),
                  replace(base, speaker=-1, source="direct"), replace(base, speaker=99)):
            self.owner.classify.return_value = p
            self.chat.reply("Bo vreks Amy's vidlet holds 7 beads.")
            self.assertIsNone(self.mem.last)
            self.assertFalse(self.chat.concepts.records)
            self.assertFalse(self.mem.facts)
        self.owner.classify.side_effect = RuntimeError("unavailable")
        for text in ("A vreks holds 6 beads.", "Vreks vreks Amy's vidlet holds 7 beads.",
                     "A vreks holds 6 beads / unit."):
            self.chat.reply(text)
        self.backup.classify.assert_not_called()
        self.assertFalse(self.chat.concepts.records)
        self.assertFalse(self.mem.facts)

    def test_occupied_identifiers_and_existing_facts(self):
        self.owner.classify.return_value = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        self.chat.reply("Amy's vidlet holds 5 beads.")
        before = self.mem.facts.copy()
        self.assertTrue(before)
        for word in ("Amy", "Vidlet", "Beads"):
            self.teach(f"{word} means says.")
        self.assertFalse(self.mem.words.entries)
        self.teach(self.lesson)
        self.owner.classify.return_value = Reading("correct", "individual", "direct", 5, 8, 7, 2)
        self.chat.reply("Bo vreks Amy's vidlet holds 7 beads.")
        self.assertEqual(before, self.mem.facts)

    def test_class_forms_and_units_stay_available_and_the_last_proposal_expires(self):
        self.owner.classify.return_value = Reading("assert", "class", "direct", 1, 4, 3)
        self.chat.reply("A vidlet holds 5 beads.")
        self.assertIn("vidlet", self.chat.concepts.records)
        for word in ("vidlet", "vidlets", "beads"):
            self.teach(f"{word} means says.")
            self.assertFalse(self.mem.words.entries)
            self.assertTrue(self.mem.words.last)
            self.chat.reply("Why?")
            self.assertIsNone(self.mem.words.last)

    def test_declined_lessons_do_not_intercept_an_existing_class(self):
        self.owner.classify.return_value = Reading("assert", "class", "direct", 1, 4, 3)
        self.chat.reply("A vidlet holds 5 beads.")
        self.teach(self.lesson)
        self.owner.classify.return_value = "other"
        self.reader.classify.return_value = Lesson("report")
        for name in ("vidlet", "vidlets"):
            self.owner.reset_mock()
            self.chat.reply(f"Bo said that a full {name} is a shome.")
            self.assertIsNone(self.mem.words.last)
            self.owner.classify.assert_called_once()
        self.owner.reset_mock()
        self.chat.reply("Bo vreks a full vidlet is a shome.")
        self.assertEqual(self.mem.words.last, Lesson("report"))
        self.owner.classify.assert_not_called()
        self.assertEqual(set(self.mem.words.entries), {"vreks"})


@unittest.skipUnless(find_spec("torch") and all(
    (ROOT/"results"/"report-readers"/f"full-{s}.pt").is_file() for s in (11, 23, 47)),
    "requires frozen report panel")
class SuppliedPanel(unittest.TestCase):
    def test_opposite_lessons_flip_only_attitude(self):
        import scope_reader
        registry = Registry()
        scope_reader.register(registry, ROOT/"results")
        teacher = Mock(familiar=frozenset(("says", "thinks")))
        registry.register("report_vocabulary", 1, "supplied", lambda: teacher)
        for endpoint in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        for swap in (True, False):
            chat = Chat(registry=registry, concepts=True)
            chat.reply("Milo's glippet holds 5 eggs.")
            mem = chat.concepts.instances
            before = mem.facts.copy()
            teacher.classify.return_value = Lesson("teach", 0, 2)
            for i, word in enumerate(("brels", "tleks")):
                chat.reply(f"{word} means {'thinks' if swap ^ i else 'says'}.")
            teacher.classify.return_value = Lesson("other")
            for (i, word), modal in product(enumerate(("brels", "tleks")), (True, False)):
                text = f"Zara {word} Milo's glippet {'might' if modal else 'can'} hold 8 eggs."
                chat.reply(text)
                d = mem.last
                self.assertEqual((d.tentative, d.possible, d.claim.text), (bool(swap ^ i), modal, text))
                self.assertEqual(before, mem.facts)
                self.assertFalse(chat.concepts.records)
