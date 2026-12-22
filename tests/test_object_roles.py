"""Exercise the interpreter with fixed token roles, independently of training."""

from importlib.util import find_spec
from itertools import permutations
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from concepts import Proposal, Record
from object_roles import Reading, definition, inventory, read_turn
from relation_types import Utterance

RESULTS = Path(__file__).resolve().parents[1] / "experiments" / "results"
WEIGHTS = [RESULTS / folder / f"{arm}-{seed}.pt"
           for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"),
                               ("object-readers", "bound"), ("object-readers", "veto"))
           for seed in (11, 23, 47)]


@unittest.skipUnless(find_spec("torch") and all(p.is_file() for p in WEIGHTS), "local chat weights")
class LearnedObjects(unittest.TestCase):
    def setUp(self):
        from dialogue import Chat
        for target in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(target, side_effect=AssertionError(target)))
        self.chat = Chat(concepts=True)
        self.say = self.chat.reply
        self.say("A vek holds 6 pins.")
        self.say("A full vek is a gev.")

    def test_shuffled_report_and_failed_replacement(self):
        self.assertIn("Matching positions: 1.", self.say(
            "My 2 veks: 3 pins in the second, 6 pins in the first."))
        self.assertIn("#1 (6)", self.say("Why?"))
        store = self.chat.concepts.relations
        self.assertEqual(store.inventory["vek"].values, (6, 3))
        self.say("My veks: the eighth has 3 pins, the first has 6 pins.")
        self.assertEqual(store.inventory["vek"].values, (6, 3))
        self.assertIn("Matching positions: 1.", self.say("How many gevs?"))

    def test_missing_network_cannot_fall_back_to_mention_order(self):
        binding = self.chat.concepts.objects
        from reader_registry import Binding
        self.chat.concepts.objects = Binding("objects", 1, "missing", lambda: None)
        self.say("My 2 veks: 3 pins in the second, 6 pins in the first.")
        self.assertFalse(self.chat.concepts.relations.inventory)
        self.chat.concepts.objects = binding

    def test_scope_check_does_not_teach_from_approximation(self):
        self.say("reset")
        self.say("A vek holds about 6 pins.")
        self.assertFalse(self.chat.concepts.records)

    def test_no_invented_terms_in_checkpoints(self):
        for model in self.chat.concepts.objects.load().reader.models:
            self.assertTrue(set(model.vocab).isdisjoint(
                {"ziv", "zivs", "peb", "pebs", "daxs", "glippet", "florp", "vek", "gev"}))

    def test_incomplete_inventory_leaves_previous_list_intact(self):
        self.say("My veks hold 6, 3 and 1 pins.")
        old = self.chat.concepts.relations.inventory["vek"]
        line = "I went down the row of veks and counted two pins, no pins, one pin and six pins."
        self.assertIn("including zero", self.say(line))
        self.assertEqual(self.chat.concepts.relations.inventory["vek"], old)


class ObjectRoleTests(unittest.TestCase):
    record = Record("vek", "pins", 4, "A vek fits four pins.")

    def tagged(self, text, action, positions):
        sentence = read_turn(text)
        self.assertIsInstance(sentence, Utterance)
        tags = ["none"] * len(sentence.tokens)
        for index, tag in positions.items():
            tags[index] = tag
        return sentence, Reading(action, tuple(tags))

    def test_definition_copies_addresses_in_either_order(self):
        for text, name, unit, capacity in (
            ("One vek fits four pins.", 1, 4, 3),
            ("Six pins fit in a vek.", 5, 1, 0),
        ):
            args = self.tagged(text, "define", {name: "name", unit: "unit", capacity: "capacity"})
            self.assertEqual(definition(*args), Proposal("define", name, unit, capacity))

    def test_definition_requires_one_complete_binding(self):
        tags = {1: "name", 3: "capacity", 4: "unit"}
        for change in ({1: "none"}, {3: "none"}, {4: "none"}, {0: "name"}, {0: "unit"},
                       {3: "unit", 4: "capacity"}, {1: "capacity", 3: "name"},
                       {3: "count"}, {3: "value"}, {1: "none", 5: "name"}):
            with self.subTest(change=change):
                self.assertIsNone(definition(*self.tagged("A vek holds 4 pins.", "define", tags | change)))
        for text in ("A vek holds 0 pins.", "A vek holds 4 pins or 5.",
                     "A vek holds 4 veks.", "A vek holds 4 pin."):
            with self.subTest(text=text):
                self.assertIsNone(definition(*self.tagged(text, "define", tags)))
        for changes in ({6: "capacity"}, {6: "capacity", 7: "unit"},
                        {6: "value"}, {6: "count"}, {6: "1"}):
            args = self.tagged("A vek holds 4 pins or 4 pins.", "define", tags | changes)
            self.assertIsNone(definition(*args))

    def test_unreadable_numbers_do_not_become_integers(self):
        for t in ("", "3.25", "-2", "4%", "1/3", "100000001", "one hundred"):
            with self.subTest(text=t):
                self.assertIsNone(read_turn(t))

    def test_count_at_either_end_and_repeated_amounts(self):
        for text, tags in (
            ("My 3 veks have 3, 0 and 3 pins.",
             {1: "count", 2: "name", 4: "value", 6: "value", 8: "value", 9: "unit"}),
            ("I put 3, 0 and 3 pins in my 3 veks.",
             {2: "value", 4: "value", 6: "value", 7: "unit", 10: "count", 11: "name"}),
            ("My veks have three pins, zero pins and 3 pins.",
             {1: "name", 3: "value", 4: "unit", 6: "value", 7: "unit", 9: "value", 10: "unit"}),
        ):
            with self.subTest(text=text):
                self.assertEqual(inventory(*self.tagged(text, "list", tags), self.record), (3, 0, 3))

    def test_indexed_clauses_can_name_the_object_before_or_after_the_amount(self):
        text = "My veks: the third one has one pin, the first has four and the second has zero."
        args = self.tagged(text, "indexed", {1: "name", 7: "3", 8: "unit", 13: "1", 18: "2"})
        self.assertEqual(inventory(*args, self.record), (4, 0, 1))
        text = "I put 0 pins in the second of my 3 veks, four in the third, and 1 pin in the first."
        args = self.tagged(text, "indexed", {2: "2", 3: "unit", 9: "count", 10: "name",
                                             12: "3", 18: "1", 19: "unit"})
        self.assertEqual(inventory(*args, self.record), (1, 0, 4))

    def test_all_six_slot_permutations_reconstruct_the_same_inventory(self):
        record = Record("vek", "pins", 5, "A vek fits five pins.")
        for order in permutations(range(6)):
            text = "veks " + " ".join(map(str, order)) + " pins"
            tags = ("name", *(str(i+1) for i in order), "unit")
            result = inventory(read_turn(text), Reading("indexed", tags), record)
            self.assertEqual(result, (0, 1, 2, 3, 4, 5), order)

    def test_indices_must_be_contiguous_and_unique(self):
        sentence = read_turn("Veks hold 3 4 2 pins")
        for addresses in (("1", "1", "2"), ("2", "3", "4"), ("1", "2", "4"),
                          ("1", "2", "7"), ("0", "1", "2"), ("1", "2", "value"),
                          ("1", "none", "2"), ("capacity", "1", "2")):
            with self.subTest(addresses=addresses):
                reading = Reading("indexed", ("name", "none", *addresses, "unit"))
                self.assertIsNone(inventory(sentence, reading, self.record))

    def test_stated_ordinals_must_be_possible_even_if_the_reader_reindexes_them(self):
        self.assertIsNone(read_turn("The eighth of the veks has 1 pin and the first has 4 pins."))
        for word in ("first", "third"):
            args = self.tagged(f"Veks: the {word} has 1 pin, the first has 4 pins.", "indexed",
                               {0: "name", 5: "2", 6: "unit", 11: "1", 12: "unit"})
            self.assertIsNone(inventory(*args, self.record))

    def test_inventory_rejects_mismatched_record_units_or_counts(self):
        tags = {0: "count", 1: "name", 3: "value", 4: "unit", 6: "value", 7: "unit"}
        for text in ("2 veps have 1 pin and 4 pins", "2 vek have 1 pin and 4 pins",
                     "2 veks have 1 key and 4 pins", "2 veks have 1 pin and 4 keys",
                     "2 veks have 1 pin and 5 pins", "3 veks have 1 pin and 4 pins",
                     "2 veks have 1 pin and 4 pins or 1"):
            with self.subTest(text=text):
                self.assertIsNone(inventory(*self.tagged(text, "list", tags), self.record))
        for change in ({0: "none"}, {3: "none"}, {6: "count"}, {6: "1"}, {1: "none"},
                       {2: "name"}, {2: "value"}, {4: "none", 7: "none"}):
            with self.subTest(change=change):
                args = self.tagged("2 veks have 1 pin and 4 pins", "list", tags | change)
                self.assertIsNone(inventory(*args, self.record))

    def test_list_bounds(self):
        for n in (1, 2, 16, 17):
            sentence = read_turn("Veks " + "4 " * n + "pins")
            reading = Reading("list", ("name", *("value",) * n, "unit"))
            expected = (4,) * n if 2 <= n <= 16 else None
            self.assertEqual(inventory(sentence, reading, self.record), expected)

    def test_indexed_bounds_and_capacity(self):
        for text, labels in (
            ("veks 3 pins", ("name", "1", "unit")),
            ("veks 5 2 pins", ("name", "2", "1", "unit")),
            ("3 veks 4 2 pins", ("count", "name", "2", "1", "unit")),
            ("veks 0 1 2 3 4 0 1 pins", ("name", "1", "2", "3", "4", "5", "6", "7", "unit")),
        ):
            with self.subTest(text=text):
                self.assertIsNone(inventory(read_turn(text), Reading("indexed", labels), self.record))

    def test_malformed_proposals_fail_closed(self):
        for text, action, roles in (
            ("vek holds 4 pins", "define", ("name", "none", "capacity", "unit")),
            ("veks 1 2 pins", "list", ("name", "value", "value", "unit")),
        ):
            sentence = read_turn(text)
            for bad in (None, False, roles, Reading(None, roles), Reading("other", roles),
                        Reading("pass", roles), Reading(action, None), Reading(action, list(roles)),
                        Reading(action, roles[:-1]), Reading(action, roles + ("none",)),
                        Reading(action, (True, *roles[1:])), Reading(action, ([], *roles[1:])),
                        Reading(action, ("other", *roles[1:]))):
                with self.subTest(text=text, bad=bad):
                    self.assertIsNone(definition(sentence, bad))
                    self.assertIsNone(inventory(sentence, bad, self.record))
