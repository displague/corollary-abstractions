"""Model authority and arithmetic are separate from the dialogue examples."""

from pathlib import Path
import importlib.util
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

from dialogue import Chat
from local_imagination import Decision
from quantity_chat import Session
import local_dialogue


class NoNetwork(unittest.TestCase):
    def test_missing_readers_never_download(self):
        s = Session(Path("not-installed"))
        self.assertIsNone(s.reply("What is 8 per 9 for 30?", compare=False,
                                  local=False, history=[], context=""))
        self.assertEqual(s.status, "no checkpoints")

    def test_rephrase_only_a_complete_rejected_answer(self):
        with patch.object(local_dialogue, "request", side_effect=["I enjoy dancing.", "I'd dance."]) as ask:
            self.assertEqual(local_dialogue.respond("Imagine it", [], ""), "I'd dance.")
            self.assertEqual(ask.call_count, 2)
            self.assertNotIn("I enjoy dancing.", str(ask.call_args))
        with patch.object(local_dialogue, "request", return_value=None) as ask:
            self.assertIsNone(local_dialogue.respond("Imagine it", [], ""))
            ask.assert_called_once()


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires torch")
class WordSession(unittest.TestCase):
    def setUp(self):
        self.chat = Chat(compare=True, local=True, weights=Path("not-installed.pt"))
        self.ask = self.chat.reply
        self.reader = Mock()
        self.chat.problems.models = [self.reader] * 3
        self.chat.problems.status = "loaded"
        self.reader.read.return_value = (("new", 0, 1, 2), 1)
        self.patch = patch("local_imagination.respond")
        self.bridge = self.patch.start()
        self.addCleanup(self.patch.stop)
        self.bridge.return_value = Decision("other")
        proposal = patch("local_quantities.interpret", return_value=None)
        proposal.start()
        self.addCleanup(proposal.stop)
        options = patch("local_imagination.alternatives", return_value=Decision("other"))
        options.start()
        self.addCleanup(options.stop)
        self.assertIn("16 eggs", self.ask(
            "I'm baking 64 cookies. It calls for 3 eggs for every dozen cookies. How many eggs do I need?"))
        self.bridge.assert_not_called()

    def test_hypothesis_never_becomes_a_fact(self):
        self.bridge.return_value = Decision("talk", "I'd go for cinnamon.")
        self.assertIn("cinnamon", self.ask("Do you like cookies?"))
        self.bridge.return_value = Decision("choose", amount=4, unit="cookies")
        self.assertIn("4 cookies.", self.ask("How many cookies would you like from the batch?"))
        self.bridge.return_value = Decision("assume", amount=12, unit="cookies")
        self.assertIn("3 eggs", self.ask("Assume you want 12 cookies"))
        self.bridge.return_value = Decision("calculate")
        self.assertIn("3 eggs", self.ask("How many eggs will be needed for your cookies?"))
        self.assertIn("12 × 3 ÷ 12", self.ask("why?"))
        self.assertIn("16 eggs", self.ask("what were we talking about?"))
        self.assertNotIn("cookies", self.ask("what do you know about me?"))
        self.ask("reset")
        self.assertIsNone(self.chat.problems.share)
        self.assertIsNone(self.chat.problems.problem)

    def test_misread_share_cannot_override_total(self):
        for n, unit in ((65, "cookies"), (9, "cookies"), (12, "tarts")):
            self.bridge.return_value = Decision("assume", amount=n, unit=unit)
            self.assertIn("?", self.ask("Assume you want 12 cookies"))
            self.assertIsNone(self.chat.problems.share)
        self.bridge.return_value = Decision("choose", amount=4, unit="cookies")
        self.ask("How many would you like?")
        self.bridge.return_value = Decision("calculate")
        self.assertIn("?", self.ask("What about a dozen cookies?"))
        self.assertEqual(self.chat.problems.problem.compute()[0], 16)

    def test_guard_repeated_units_and_stale_references(self):
        self.reader.read.return_value = (("edit", 2, 0), -1)
        self.assertIn("?", self.ask("Actually 96 cookies."))
        self.reader.read.return_value = (("edit", 1, 0), -1)
        self.assertIn("?", self.ask("I meant 5 eggs instead of 9."))
        self.assertIn("?", self.ask("I meant 5 cookies instead of 3."))
        self.assertEqual(self.chat.problems.problem.compute()[0], 16)
        self.assertIn("32 eggs", self.ask("I meant 6 eggs instead of 3."))

    def test_an_unrelated_plan_interrupts_the_share(self):
        self.bridge.return_value = Decision("choose", amount=8, unit="cookies")
        self.ask("How many would you like?")
        self.assertIn("2500 miles", self.ask("If I walk 50 miles a day, how far could I walk in 50 days?"))
        self.assertIsNone(self.chat.problems.problem)
        self.assertIsNone(self.chat.problems.share)

    def test_failed_bridge_cannot_authorize_edit(self):
        self.reader.read.return_value = (("edit", 1, 0), -1)
        self.bridge.return_value = None
        self.assertIn("?", self.ask("Imagine you take 5 eggs"))
        self.assertEqual(self.chat.problems.problem.compute()[0], 16)

    @patch("local_imagination.alternatives", return_value=Decision("option", amount=4, unit="cookies"))
    def test_choice_never_multiplies_the_offered_options(self, classify):
        self.assertEqual(self.ask("Would you choose 4 cookies or 8?"), "I'd go for 4 cookies.")
        self.assertEqual(self.chat.problems.share, (4, "cookies"))
        self.assertEqual(self.chat.problems.problem.compute()[0], 16)
        self.assertIn("?", self.ask("Would you rather have 4 eggs or 8 eggs?"))
        classify.return_value = Decision("option", amount=80, unit="cookies")
        self.assertIn("?", self.ask("Would you like 80 cookies or 100?"))
        self.assertEqual(self.chat.problems.share, (4, "cookies"))

    def test_linker_can_veto_but_never_supply_an_edit(self):
        self.reader.read.return_value = (("edit", 1, 0), -1)
        link = Mock()
        link.select.return_value = ("pass",)
        self.chat.problems.links = [link]
        self.assertIn("?", self.ask("Use 6 eggs."))
        self.assertEqual(self.chat.problems.problem.compute()[0], 16)
