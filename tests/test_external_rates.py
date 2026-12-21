"""Offline controls for input roles, external assumptions and chat integration."""

import importlib.util
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from external_rates import Ambiguous, Book, NUM, Reading, adjacent
from dialogue import Chat

EXAMPLE = ROOT / "examples" / "rates.json"
ONE = dict(item="tiles", resource="pins", per=4, amount=3)
TWO = dict(item="metal tiles", resource="pins", per=2, amount=5)


def book(*rows):
    return Book.parse({"source": "Studio", "rates": list(rows)})


class FileTests(unittest.TestCase):
    def test_refuse_ambiguous_broken_and_out_of_range_rows(self):
        for row in (dict(ONE, per=0), dict(ONE, amount=True), dict(ONE, amount=1.2),
                    dict(ONE, item="pins"), dict(ONE, item="pins\n"), dict(ONE, amount=-1),
                    dict(ONE, item="three sheets"), dict(ONE, url="remote"), dict(ONE, per=10**10)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                book(row)
        for other in (ONE, dict(ONE, item="PINS", resource="Tiles")):
            with self.assertRaises(ValueError):
                book(ONE, other)

    def test_file_is_bounded_and_duplicate_fields_are_rejected(self):
        self.assertEqual(len(Book.parse(dict(source="a"*256, rates=[ONE])).source), 256)
        with self.assertRaises(ValueError):
            Book.parse(dict(source="a"*257, rates=[ONE]))
        with TemporaryDirectory() as d:
            path = Path(d) / "rates.json"
            path.write_text('{"source":"a","source":"b","rates":[' + json.dumps(ONE) + ']}')
            with self.assertRaisesRegex(ValueError, "Repeated"):
                Book.load(path)
            path.write_bytes(b" " * 65537)
            with self.assertRaisesRegex(ValueError, "64 KiB"):
                Book.load(path)

    def test_longest_binding_is_reversible_and_no_domain_data_enters_ids(self):
        b = book(ONE, TWO)
        a = b.request("How many pins for 7 metal tiles?")
        self.assertEqual(a.tokens, b.request("How many pins for 3 tiles?").tokens)
        self.assertEqual(a.tokens, ("how", "many", "<b>", "for", NUM, "<a>", "?"))
        self.assertEqual(a.row, 1)
        self.assertEqual(a.resolve(adjacent(a)), Reading(1, "item", 7))
        self.assertIsNone(a.resolve("resource"))
        self.assertIn("35/2 pins", b.answer(a.resolve("item"))[0])
        self.assertIn("14/5 metal tiles", b.answer(Reading(1, "resource", 7))[0])
        with self.assertRaises(Ambiguous):
            b.request("What would 6 pins give me?")

    def test_unsupported_numbers_never_become_a_partial_input(self):
        b = book(ONE)
        for amount in ("0", "2 and 5", "4/5", "20.5", "−8", "-8", "2%", "1,000",
                       "minus six", "five percent", "one hundred", "3 million",
                       "twenty-five", "four and a half", "1e4", "two dozen", "4½",
                       "three fifths", "one eighth", "100000001"):
            with self.subTest(amount=amount):
                self.assertIsNone(b.request(f"How many pins for {amount} tiles?"))
        self.assertEqual(b.request("Pins for six tiles").value, 6)
        self.assertEqual(b.request("Pins for 100000000 tiles").value, 100_000_000)

    def test_unnamed_unit_needs_context_and_known_words(self):
        b = book(ONE)
        prior = Reading(0, "item", 7)
        self.assertIsNone(b.request("And for 10?"))
        self.assertIsNone(b.request("Pins for 10 bricks?"))
        self.assertIsNone(b.request("And 10 bricks?", prior).resolve("continue", {"and"}))
        self.assertIsNone(b.request("And 10 bricks?", prior).resolve("continue", {"and"}, strict=False))
        self.assertEqual(b.request("Try 9?", prior).resolve("continue", {}, strict=False),
                         Reading(0, "item", 9))
        self.assertIsNone(b.request("And 10 pins?", prior).resolve("continue"))
        self.assertEqual(b.request("And 10?", prior).resolve("continue", {"and"}),
                         Reading(0, "item", 10))


class IntegrationTests(unittest.TestCase):
    def test_replacement_applies_to_new_chats_and_survives_reset(self):
        from reader_registry import Evidence, Limits, Registry
        plugins = Registry()
        def fixed(label):
            reader = Mock(vocab={}, strict=True)
            reader.classify.return_value = label
            return reader
        plugins.register("rates", 1, "old", lambda: fixed("pass"))
        plugins.register("rates", 1, "new", lambda: fixed("item"))
        old_chat = Chat(registry=plugins, book=book(ONE))
        def evidence(name, outcome):
            return Evidence("rates", 1, name, 10, 1.0, {
                "a": outcome, "b": "safe", "c": "complete", "d": "retained"})
        self.assertTrue(plugins.replace("rates", evidence("old", "miss"),
                                        evidence("new", "correct"), Limits(10, 2)).accepted)
        new_chat = Chat(registry=plugins, book=book(ONE))
        self.assertTrue(plugins.rollback("rates"))
        for chat, expected in ((old_chat, "unsure"), (new_chat, "6 pins"),
                               (Chat(registry=plugins, book=book(ONE)), "unsure")):
            chat.reply("reset")
            self.assertIn(expected, chat.reply("Pins for 8 tiles?"))

    def setUp(self):
        self.chat = Chat(compare=True, book=book(ONE), weights=Path("missing.pt"))
        self.say = self.chat.reply
        remote = patch("local_dialogue.request", side_effect=AssertionError("Unexpected model"))
        remote.start()
        self.addCleanup(remote.stop)

    def test_missing_weights_never_start_training(self):
        self.assertIn("couldn't load", self.say("Pins for 7 tiles?"))
        self.assertIsNone(self.chat.source.active)

    def test_existing_reports_and_why_survive_but_detours_break_ellipsis(self):
        self.say("Call me Ivo.")
        reader = Mock(vocab={"and"}, strict=True)
        reader.classify.side_effect = ["item", "continue", "resource"]
        with patch.object(self.chat.source, "binding", Mock(load=lambda: reader, classify=reader.classify)):
            self.assertIn("3 pins", self.say("How many pins for 4 tiles?"))
            self.assertIn("Studio, row 1", self.say("Why?"))
            self.assertIn("6 pins", self.say("And 8?"))
            self.assertIn("12 tiles", self.say("How many tiles with 9 pins?"))
            self.assertIn("Ivo", self.say("What is my name?"))
            self.assertIsNone(self.chat.source.active)
            self.say("And 5?")
            self.assertIsNone(self.chat.source.last)

    def test_reset_drops_hypothesis_but_not_the_file(self):
        reader = Mock(vocab={}, strict=True)
        reader.classify.return_value = "item"
        with patch.object(self.chat.source, "binding", Mock(load=lambda: reader, classify=reader.classify)):
            self.say("How many pins for 4 tiles?")
            self.assertIsNotNone(self.chat.source.active)
        self.say("reset")
        self.assertIsNone(self.chat.source.active)
        self.assertEqual(self.chat.source.book.source, "Studio")

    def test_conflicting_direction_never_executes(self):
        reader = Mock(vocab={}, strict=True)
        reader.classify.return_value = "resource"
        with patch.object(self.chat.source, "binding", Mock(load=lambda: reader, classify=reader.classify)):
            self.assertIn("unsure", self.say("How many pins for 8 tiles?"))
        self.assertIsNone(self.chat.source.last)

    def test_inference_failure_does_not_produce_a_calculation(self):
        from reader_registry import Registry
        registry = Registry()
        reader = Mock()
        reader.classify.side_effect = RuntimeError("unavailable")
        registry.register("rates", 1, "broken", lambda: reader)
        chat = Chat(book=book(ONE), registry=registry)
        self.assertIn("unsure", chat.reply("How many pins for 8 tiles?"))
        self.assertIsNone(chat.source.last)


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires PyTorch")
class ModelControls(unittest.TestCase):
    def test_exploratory_distance_control_ties_and_ellipsis(self):
        from source_trial import nearest
        b = book(ONE)
        self.assertEqual(nearest(b.request("A count of 12 under pins goes with how many tiles?")),
                         "resource")
        self.assertEqual(nearest(b.request("Tiles 6 pins?")), "pass")
        self.assertEqual(nearest(b.request("And 9?", Reading(0, "item", 5))), "continue")

    def test_both_directions_swap_with_labels_and_history(self):
        from source_support import alternatives, mirror
        vocab = {"<a>": 2, "<b>": 3, NUM: 4}
        t = ("<a>", NUM, "<b>")
        self.assertEqual(mirror(t), ("<b>", NUM, "<a>"))
        self.assertEqual(list(alternatives(t, "item", vocab)),
                         list(alternatives(mirror(t), "resource", vocab))[::-1])

    def test_history_feature_agrees_in_training_and_chat(self):
        from source_reader import encode
        for prior, live in ((False, None), (True, "resource"), (True, "item")):
            self.assertEqual(encode((NUM,), prior, {}, unordered=False),
                             encode((NUM,), live, {}, unordered=False))
            self.assertEqual(encode((NUM,), live, {}, unordered=False)[-1], int(prior))

    def test_control_loses_order_and_generator_never_inserts_source_values(self):
        from source_reader import encode
        from train_source_reader import examples
        vocab = {"<a>": 2, "<b>": 3, NUM: 4}
        a, b = ("<a>", NUM, "<b>"), ("<b>", NUM, "<a>")
        for unordered in (True, False):
            self.assertEqual(encode(a, None, vocab, unordered=unordered)
                             == encode(b, None, vocab, unordered=unordered), unordered)
        for tokens, _, _ in examples():
            self.assertEqual(tokens.count(NUM), 1)
            self.assertFalse(any(t.isdecimal() for t in tokens))

    @unittest.skipUnless((ROOT / "experiments/results/source-rates/ordered-11.pt").is_file(),
                         "requires source reader checkpoints")
    def test_same_question_different_file_no_network(self):
        with patch("socket.socket.connect", side_effect=AssertionError("Unexpected connection")):
            for amount in (3, 7):
                chat = Chat(book=book(dict(ONE, amount=amount)))
                self.assertIn(f"{amount*2} pins", chat.reply("How many pins for 8 tiles?"))
                self.assertEqual(chat.source.last, Reading(0, "item", 8))
            chat = Chat(book=Book.load(EXAMPLE))
            self.assertIn("16 eggs", chat.reply("How many eggs for 64 cookies?"))
            self.assertIn("24 cookies", chat.reply("What if I only have six eggs?"))
            self.assertIn("36 cookies", chat.reply("And for 9?"))
