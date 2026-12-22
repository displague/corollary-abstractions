"""Hold the reader output fixed to test address validation and exact execution."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from concepts import Record
from relation_types import COMPARISONS, CONDITIONS, Parse, read
from relations import Inventory, Relations, Rule, classify, extract


class InterpreterTests(unittest.TestCase):
    def setUp(self):
        self.vek = Record("vek", "pins", 4, "A vek fits four pins.")
        self.records = {"vek": self.vek}
        self.session = Relations(None)

    def apply(self, text, proposal):
        return self.session.accept(self.records, read(text), proposal, text)

    def teach(self):
        self.apply("A full vek is a nim.", Parse("full", 2, 5))
        self.assertEqual(self.session.rules["nim"].name, "vek")

    def test_predicates_at_both_endpoints_and_the_threshold(self):
        inventory = Inventory((0, 1, 2, 3, 4), "Ordered by fill")
        expected = {
            "full": (5,), "empty": (1,), "partial": (2, 3, 4), "not_full": (1, 2, 3, 4),
            "lt": (1, 2), "le": (1, 2, 3), "eq": (3,), "ge": (3, 4, 5), "gt": (4, 5),
        }
        self.assertEqual(set(expected), set(CONDITIONS))
        for op, positions in expected.items():
            with self.subTest(op=op):
                rule = Rule("vek", "nim", op, 2 if op in COMPARISONS else None, "test")
                self.assertEqual(classify(self.vek, rule, inventory).matches, positions)

    def test_pointers_supply_direction_and_threshold_including_zero(self):
        text = "A nim is a vek holding exactly zero pins."
        sentence = read(text)
        expected = Rule("vek", "nim", "eq", 0, text)
        self.assertEqual(extract(Parse("eq", 4, 1, 7), sentence, text), expected)
        self.assertEqual(extract(Parse("eq", 1, 4, 7), sentence, text).name, "nim")
        self.assertIsNone(self.apply(text, Parse("eq", 1, 4, 7)))
        self.assertFalse(self.session.rules)
        self.apply(text, Parse("eq", 4, 1, 7))
        self.assertEqual(self.session.rules["nim"], expected)

    def test_threshold_unit_must_match_the_named_record(self):
        proposal = Parse("ge", 1, 9, 5, unit=6)
        self.assertIsNone(self.apply("A vek with at least 2 keys is a nim.", proposal))
        self.assertFalse(self.session.rules)
        self.apply("A vek with at least 2 pins is a nim.", proposal)
        self.assertEqual(self.session.rules["nim"].limit, 2)
        self.apply("Veks hold 0, 2, 3 pins.", Parse("observe", 0, 7))
        self.assertEqual(self.session.last[0].matches, (2, 3))

    def test_no_rule_from_invalid_addresses_or_arity(self):
        for bad in (None, "gt", Parse("unknown", 1, 2), Parse("pass"),
                    Parse("gt", True, 2, 3), Parse("gt", None, 2, 3),
                    Parse("gt", 1, -2, 3), Parse("gt", 1, 2, 200),
                    Parse("gt", 1, 2, 3, unit=900), Parse("gt", 1, 2, 3, unit=None),
                    Parse("gt", 1, 2, 0), Parse("gt", 1, 1, 3),
                    Parse("gt", 1, 3, 3), Parse("gt", 1, 2),
                    Parse("full", 1, 2), Parse("full", 1, 2, 3)):
            with self.subTest(proposal=bad):
                self.assertIsNone(self.apply("A vek nim 3.", bad))
        self.assertIsNone(self.apply("vek nim 3 or 4", Parse("ge", 0, 1, 2)))
        self.assertFalse(self.session.rules)
        for bad in ("", "3.5", "$3", "-1", "1/4", "one hundred", "100000001", "3%"):
            with self.subTest(number=bad):
                self.assertIsNone(read(bad))

    def test_repeated_magnitudes_preserve_order_and_count_is_excluded_once(self):
        self.teach()
        line = "3 veks hold 4, 3, 4 pins."
        reply, basis = self.apply(line, Parse("observe", 1, 8, 0))
        result, = self.session.last
        self.assertEqual(result.values, (4, 3, 4))
        self.assertEqual(result.matches, (1, 3))
        self.assertEqual(self.records["vek"].count, 3)
        self.assertIn("2 of 3", reply)
        for source in (self.vek.source, result.rule.source, line):
            self.assertIn(source, basis)
        self.apply("Veks hold zero, 1 pins.", Parse("observe", 0, 5))
        self.apply("How many nims?", Parse("ask", 2))
        self.assertEqual(self.session.last[0].values, (0, 1))
        self.assertEqual(self.session.last[0].matches, ())

    def test_rejected_observations_do_not_replace_the_previous_inventory(self):
        proposal = Parse("observe", 0, 5)
        line = "Veks hold 4, 2 pins."
        self.assertIsNone(self.apply(line, proposal))  # No rule yet.
        self.teach()
        self.apply(line, proposal)
        self.records["taf"] = Record("taf", "keys", 5, "A taf fits five keys.")
        prior = self.records.copy()
        for text, reading in (
            ("Veks hold 4, 5 pins.", proposal), ("Veks hold 4, 2 keys.", proposal),
            ("Veks hold 1, 2 pins and tafs.", proposal),
            ("3 veks hold 4, 2 pins.", Parse("observe", 1, 6, 0)),
            ("Veks hold 4 pins.", Parse("observe", 0, 3)),
        ):
            with self.subTest(text=text):
                self.apply(text, reading)
                self.assertFalse(self.session.last)
                self.assertEqual(self.records, prior)
                self.assertEqual(self.session.inventory["vek"].source, line)
                self.apply("How many nims?", Parse("ask", 2))
                self.assertEqual(self.session.last[0].matches, (1,))

    def test_conflict_preserves_source_and_unknown_references_give_no_verdict(self):
        self.teach()
        first = self.session.rules.copy()
        self.apply("A nim is an empty vek.", Parse("empty", 5, 1))
        self.apply("A full vek is a nims.", Parse("full", 2, 5))
        self.apply("A full vek is a vek.", Parse("full", 2, 5))
        self.apply("A full vek is pins.", Parse("full", 2, 4))
        self.assertEqual(self.session.rules, first)
        self.assertIsNone(self.apply("How many zols?", Parse("ask", 2)))
        self.records.clear()
        self.assertIsNone(self.apply("How many nims?", Parse("ask", 2)))
        self.assertFalse(self.session.last)

    def test_distinct_terms_with_a_shared_unit_keep_separate_lists_and_capacities(self):
        self.records["taf"] = Record("taf", "pins", 6, "A taf fits six pins.")
        self.teach()
        self.apply("A full taf is a zol.", Parse("full", 2, 5))
        self.apply("Veks hold 4, 2 pins.", Parse("observe", 0, 5))
        self.apply("Tafs hold 4, 6 pins.", Parse("observe", 0, 5))
        self.assertEqual(self.session.last[0].matches, (2,))
        self.apply("How many nims?", Parse("ask", 2))
        self.assertEqual(self.session.last[0].matches, (1,))
        self.assertEqual(self.session.last[0].values, (4, 2))


RESULTS = Path(__file__).resolve().parents[1] / "experiments" / "results"
WEIGHTS = [RESULTS / folder / f"{arm}-{seed}.pt"
           for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"))
           for seed in (11, 23, 47)]


@unittest.skipUnless(find_spec("torch") and all(p.is_file() for p in WEIGHTS),
                     "requires local concept and relationship weights")
class FrozenChatTests(unittest.TestCase):
    def setUp(self):
        from dialogue import Chat
        for target in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(target, side_effect=AssertionError(target)))
        self.chat = Chat(concepts=True)
        self.say = self.chat.reply
        self.say("A glippet is a container that holds twelve marbles.")

    def test_conversation_and_history(self):
        self.assertIn("teach a label", self.chat.welcome())
        self.say("A glippet becomes a florp when it's completely full.")
        response = self.say("I have three glippets containing twelve, eight and twelve marbles respectively.")
        self.assertIn("2 of 3 glippets", response)
        self.assertIn("Item 2 needs 4 more", response)
        self.assertIn("becomes a florp", self.say("Why?"))
        self.assertIn("1, 3", self.say("How many florps do I have?"))
        self.assertIn("32 marbles in all, with room for 4", self.say("How much space is left?"))
        self.say("I have three glippets.")
        self.assertFalse(self.chat.concepts.relations.inventory)
        self.assertNotIn("2 of 3", self.say("What's a florp?"))
        self.say("reset")
        self.assertFalse(self.chat.concepts.relations.rules)
        self.assertFalse(self.chat.concepts.records)

    def test_label_first_and_threshold_reapplication(self):
        self.say("Does a glippet become a florp when it is full?")
        rules = self.chat.concepts.relations
        self.assertFalse(rules.rules)
        self.say("A plonk is a glippet holding at least six marbles.")
        self.assertEqual(rules.rules["plonk"].limit, 6)
        self.say("My glippets hold 0, 6 and 7 marbles.")
        self.assertEqual(rules.last[0].matches, (2, 3))
        self.say("My glippets hold 7, 1 and 5 marbles.")
        self.assertEqual(rules.last[0].matches, (1,))


@unittest.skipUnless(find_spec("torch"), "requires PyTorch for the trainer")
class TrainingTests(unittest.TestCase):
    def test_encoded_supervision_is_consistent_and_anonymous(self):
        from train_relations import examples, inputs, MARKERS
        rows = examples()
        self.assertEqual(len(rows), 32768)
        vocab, _ = inputs(rows, "cpu")
        self.assertTrue(set(vocab).isdisjoint(MARKERS | {"glippet", "florp"}))

    def test_retrieval_alignment_excludes_replaced_words(self):
        from relation_retrieval import align
        self.assertEqual(align(("a", "b", "c"), ("x", "a", "k", "c")),
                         {-1: -1, 0: 1, 2: 3})

    def test_boundary_probe_changes_only_the_rule_and_flips_ties(self):
        from relation_interventions import move_boundary, rename
        from relation_trial import expected
        case = dict(name="vek", label="nim", op="lt", limit=3, capacity=7,
                    values=[3, 7, 2, 3], turns=["A vek holds 7 pins.",
                    "A nim is a vek holding fewer than three pins.", "My veks hold 3, 7, 2, 3 pins."])
        changed = move_boundary(case)
        self.assertEqual(changed["turns"][1], "A nim is a vek holding fewer than four pins.")
        self.assertEqual(expected(case, case["values"]), (3,))
        self.assertEqual(expected(changed, changed["values"]), (1, 3, 4))
        self.assertEqual(rename(rename(case)), case)
