"""Separate exact state transitions from optional learned proposals."""

import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from concepts import Proposal, Store, tokenize
from dialogue import Chat
from reader_registry import Registry

REPLAY = ROOT / "experiments/results/concept-readers"
DEFINE = Proposal("define", name=1, unit=4, number=3)
COUNT = Proposal("count", name=3, number=2)
FILL = Proposal("fill", number=3)


class Fixed:
    """Return a test-supplied proposal regardless of what the message says."""
    proposal = Proposal("pass")

    def classify(self, request):
        return self.proposal


class ConceptControls(unittest.TestCase):
    def test_previous_reader_can_boot_without_removing_the_successor(self):
        from concepts import register
        registry = Registry()
        register(registry, REPLAY, default="replay")
        self.assertEqual(registry.active("concepts"), "replay")
        self.assertIsNotNone(registry.bind("concepts", 1, name="composed"))

    def setUp(self):
        self.reader = Fixed()
        self.registry = Registry()
        self.registry.register("concepts", 1, "fixed", lambda: self.reader)
        self.chat = Chat(concepts=True, registry=self.registry, weights=Path("missing/reader.pt"))
        self.store = self.chat.concepts
        self.block = patch("local_dialogue.request", side_effect=AssertionError("Unexpected Ollama"))
        self.block.start()
        self.addCleanup(self.block.stop)

    def say(self, proposal, text):
        self.reader.proposal = proposal
        return self.chat.reply(text)

    def prepare(self):
        self.assertIn("12 pins", self.say(DEFINE, "A vek holds 12 pins."))
        self.assertIn("36 pins", self.say(COUNT, "I have three veks."))

    def test_context_can_be_interrupted_and_recovered_by_name(self):
        self.prepare()
        self.say(Proposal("pass"), "Call me Noor.")
        self.assertIsNone(self.store.active)
        self.say(FILL, "Each one contains eight.")
        self.assertIsNone(self.store.last)
        self.assertIsNone(self.store.records["vek"].fill)
        self.assertIn("12 pins", self.say(Proposal("recall", name=3), "What is a vek?"))
        self.assertIn("24 pins", self.say(FILL, "Each one contains eight."))
        basis = self.chat.reply("Why?")
        for part in ("A vek holds 12 pins.", "I have three veks.", "Each one contains eight.",
                     "3 × 12 = 36", "3 × 8 = 24", "36 − 24 = 12"):
            self.assertIn(part, basis)
        self.assertEqual(self.store.active, "vek")
        self.assertIn("12 more", self.say(Proposal("free"), "How much space is free?"))

    def test_capacity_does_not_imply_actual_fill_or_survive_as_occupancy(self):
        self.prepare()
        self.assertIn("how many", self.say(Proposal("total"), "How many in all?"))
        self.assertIsNone(self.store.records["vek"].fill)
        self.assertEqual(self.store.active, "vek")
        self.say(Proposal("fill", name=1, number=3), "Each vek contains 4.")
        self.assertEqual(self.store.records["vek"].fill, 4)
        self.assertIn("exceeds", self.say(FILL, "Each one contains 13."))
        self.assertEqual(self.store.active, "vek")
        self.assertEqual(self.store.records["vek"].fill, 4)
        self.assertIn("48 pins", self.say(COUNT, "I have 4 veks."))
        self.assertIsNone(self.store.records["vek"].fill)
        self.assertFalse(self.store.records["vek"].fill_source)

    def test_definition_conflict_wrong_unit_and_ambiguous_reference_preserve_state(self):
        self.prepare()
        original = self.store.records["vek"]
        self.assertIn("conflict", self.say(DEFINE, "A vek holds 3 pins."))
        self.say(DEFINE, "A nim holds 6 bolts.")
        self.say(Proposal("fill", name=1, unit=4, number=3), "Each vek has 5 bolts.")
        self.assertIsNone(self.store.last)
        self.say(Proposal("recall", name=1), "Explain veks and nims.")
        self.assertIsNone(self.store.last)
        self.assertEqual(self.store.records["vek"], original)
        self.assertEqual(self.store.records["nim"].capacity, 6)

    def test_invalid_counts_cannot_write_a_partial_quantity(self):
        for amount in ("0", "100000001", "-5", "3%", "7.5", ".5", "$5", "6/7", "4½", "1,500", "5e2",
                       "minus six", "twenty-five", "two dozen", "3 and 4", "one or 8"):
            with self.subTest(amount=amount):
                text = f"A vek holds {amount} pins."
                unit = tokenize(text).index("pins")
                for pointer in range(3, unit):
                    self.reader.proposal = Proposal("define", name=1, unit=unit, number=pointer)
                    self.assertIsNone(self.store.reply(text))
                self.assertFalse(self.store.records)
        self.reader.proposal = DEFINE
        self.store.reply("A vek holds 100000000 pins.")
        self.assertEqual(self.store.records["vek"].capacity, 100_000_000)

    def test_bad_reader_outputs_cannot_create_concepts(self):
        for text in ("A vek holds 12 veks.", "A vek holds 12 pin."):
            self.reader.proposal = DEFINE
            self.assertIsNone(self.store.reply(text))
        for p in (None, "define", Proposal("run"), Proposal("pass"), Proposal("define"),
                  Proposal("define", True, 4, 3), Proposal("define", -2, 4, 3),
                  Proposal("define", 1, 6, 3), Proposal("define", 1, 4, 2),
                  Proposal("define", 3, 4, 3), Proposal("define", 1, 1, 3)):
            with self.subTest(proposal=p):
                self.reader.proposal = p
                self.assertIsNone(self.store.reply("A vek holds 12 pins."))
                self.assertFalse(self.store.records)

    def test_reset_and_new_sessions_share_a_reader_but_no_records(self):
        self.prepare()
        self.assertFalse(Store(self.store.binding).records)
        self.chat.reply("reset")
        self.assertIs(self.chat.concepts.binding, self.store.binding)
        self.assertFalse(self.chat.concepts.records)
        self.assertIsNone(self.chat.concepts.active)
        self.say(Proposal("recall", name=3), "What is a vek?")
        self.assertIsNone(self.chat.concepts.last)

    def test_optional_reader_is_off_unless_requested_and_missing_is_safe(self):
        self.assertIsNone(Chat(registry=self.registry).concepts)
        chat = Chat(concepts=True, registry=Registry())
        self.assertIn("unavailable", chat.welcome())
        chat.reply("A vek holds 12 pins.")
        self.assertFalse(chat.concepts.records)


@unittest.skipUnless(importlib.util.find_spec("torch") and all(
    (REPLAY / f"replay-{seed}.pt").is_file() for seed in (11, 23, 47)
), "requires PyTorch and three replay checkpoints")
class InstalledReplay(unittest.TestCase):
    def test_active_binding_uses_an_unseen_definition_for_real_contents(self):
        chat = Chat(concepts=True)
        self.assertEqual(chat.concept_binding.name, "composed")
        self.assertIn("6 coins", chat.reply("A ralgup is a tiny purse that holds a maximum of 6 coins."))
        self.assertIn("60 coins", chat.reply("So far I've collected ten ralgups."))
        self.assertIn("20 coins in all, with room for 40 more",
                      chat.reply("They're mostly empty, just two coins apiece."))
        self.assertIn("6 coins", chat.reply("Tell me again what a ralgup is."))

    def test_composed_reader_requires_agreement_and_literal_evidence(self):
        from concept_reader import Composed
        from concepts import Request
        model = Composed.__new__(Composed)
        r = Request(("five", "pins", "each"), ((0, 5),), "vek", (), "pins")
        votes = [Proposal("fill", name=1), Proposal("fill", number=0), Proposal("pass")]
        self.assertEqual(model.resolve(r, votes), Proposal("fill", unit=1, number=0))
        other = Request(r.tokens, r.amounts, "vek", (), "tiles")
        self.assertEqual(model.resolve(other, votes), Proposal("pass"))
        conflict = Request(("six", "keys", "for", "veks"), ((0, 6),), "vek", ("vek",), "pins")
        contrary = Proposal("count", name=1, number=0)
        self.assertEqual(model.resolve(conflict, [contrary]*3), contrary)
        pronoun = Request(("each", "one", "contains", "pins"), ((1, 1),), "vek", (), "pins")
        self.assertEqual(model.resolve(pronoun, [Proposal("fill")]*3), Proposal("fill"))
        votes[1] = Proposal("count", number=0)
        self.assertEqual(model.resolve(r, votes), Proposal("pass"))

    def test_glippet_conversation_without_generation_or_training(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network")), \
                patch("local_dialogue.request", side_effect=AssertionError("Unexpected Ollama")), \
                patch("torch.Tensor.backward", side_effect=AssertionError("Unexpected training")):
            chat = Chat(concepts=True, compare=True)
            self.assertIn("12 marbles", chat.reply("A glippet is a container that holds twelve marbles."))
            self.assertIn("36 marbles", chat.reply("I have three glippets."))
            fill = chat.reply("Actually, each one contains only eight.")
            self.assertIn("24 marbles", fill)
            self.assertIn("12 more", fill)
            self.assertIn("36 − 24 = 12", chat.reply("Why?"))
            chat.reply("Call me Petra.")
            self.assertIsNone(chat.concepts.active)
            self.assertIn("12 marbles", chat.reply("What's a glippet?"))
            self.assertEqual(chat.concepts.last[0], "recall")
            self.assertIn("36 marbles", chat.reply("What is the total capacity of my glippets?"))
            self.assertIn("12 more", chat.reply("How much room is left?"))
