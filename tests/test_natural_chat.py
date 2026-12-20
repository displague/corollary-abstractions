"""Conversation behavior and provenance. Local weights are optional, never fetched."""

from contextlib import redirect_stdout
from fractions import Fraction
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
if importlib.util.find_spec("torch") is None:
    raise unittest.SkipTest("natural reader requires PyTorch")

import compare_natural as benchmark  # noqa: E402
import natural_model  # noqa: E402
import natural_rules  # noqa: E402
from natural_chat import Conversation  # noqa: E402
from natural_language import scan  # noqa: E402
from scale_reader import Reading  # noqa: E402


class ChatTests(unittest.TestCase):
    def setUp(self):
        # Duplicate the rule for deterministic session tests on clean checkouts.
        self.chat = Conversation(natural_rules, compare=True)

    def test_correction_explanation_transfer_and_reset(self):
        s = self.chat
        self.assertIn("2/3", s.reply("How dense will it be if mass doubles and volume triples?"))
        self.assertIn("density halves", s.reply("Actually, make the volume four times as large."))
        self.assertIn("mass_density", s.reply("Can you explain that?"))
        self.assertIn("molarity halves", s.reply("Would that also work for molarity?"))
        self.assertIn("molarity doubles", s.reply("Keep the volume fixed."))
        self.assertIn("volume", s.reply("What if I also triple the volume?"))
        self.assertEqual(s.last.changes, {"moles": 2, "volume": 3})
        self.assertIn("radius", s.reply("Call the radius reach"))
        self.assertIn("fresh", s.reply("call density if mass doubles x"))
        s.reply("reset")
        self.assertIsNone(s.last)
        self.assertTrue(s.compare)
        self.assertNotIn("reach", s.lexicon)
        self.assertFalse(s.steps)
        self.assertIn("first", s.reply("Why is that?"))

    def test_resolve_a_missing_result_then_amount(self):
        s = self.chat
        self.assertIn("Which result", s.reply("What if I double mass?"))
        self.assertIn("density doubles", s.reply("Density please"))
        self.assertIn("25% more", s.reply("Make that 25% more"))
        self.assertIn("5/8", s.reply("And if I double volume too?"))
        self.assertIn("Which input", s.reply("Actually, triple it"))
        self.assertEqual(s.steps[-1].factor, Fraction(5, 8))
        self.assertIn("density halves", s.reply("What about density if volume doubles?"))

    def test_edits_can_retract_or_replace_the_previous_input(self):
        s = self.chat
        s.reply("What happens to density when I double the mass?")
        self.assertIn("density halves", s.reply("Actually I meant to double the volume instead."))
        s.reply("Double mass and triple volume.")
        self.assertIn("density doubles", s.reply("Now halve the volume but keep everything else fixed."))
        s.reply("Double mass and triple volume.")
        self.assertIn("1/3", s.reply("Double the mass and triple the volume. Ignore the change to mass."))
        self.assertEqual(s.last.changes, {"volume": 3})
        s.reply("If I double the first charge and triple the distance, how does electric force change?")
        reply = s.reply("Actually double the second charge instead of the first charge.")
        self.assertIn("2/9", reply)
        self.assertEqual(s.last.changes, {"second charge": 2, "distance": 3})
        s.reply("If I double mass, what happens to kinetic energy?")
        reply = s.reply("With the same doubled mass, how does kinetic energy change if speed halves?")
        self.assertIn("kinetic energy halves", reply)

    def test_retaining_a_revision_survives_only_and_instead(self):
        s = self.chat
        s.reply("Call the mass payload")
        for text in (
            "Actually, the volume only doubles, keeping the revised mass.",
            "The volume only doubles, keeping the new payload.",
            "Keeping the revised mass, the volume only doubles.",
            "Actually, double the volume instead, keeping the revised mass.",
        ):
            with self.subTest(text=text):
                s.reply("If mass triples and volume quadruples, what happens to density?")
                reply = s.reply(text)
                self.assertIn("50% more", reply)
                self.assertEqual(s.last.changes, {"mass": 3, "volume": 2})
                self.assertEqual(s.steps[-1].factor, Fraction(3, 2))
        self.assertIn("density halves", s.reply("Only the volume doubles."))
        self.assertEqual(s.last.changes, {"volume": 2})

    def test_contradictory_or_missing_revisions_leave_the_answer_alone(self):
        s = self.chat
        s.reply("If mass triples and volume quadruples, what happens to density?")
        previous = s.last
        s.assist = True
        with patch("scale_assist.propose") as fallback:
            for text in (
                "Double the volume, keeping the revised distance.",
                "Double the mass, keeping the revised mass.",
                "Double the volume, keeping that shorter mass.",
                "Double the volume, don't keep the revised mass.",
                "Double the volume instead of keeping the revised mass.",
                "Actually, the volume only doubles, no longer keeping the revised mass.",
                "Only double the volume, but reject keeping the revised mass.",
                "From scratch double the volume, keeping the revised mass.",
                "If speed doubles what happens to kinetic energy, keeping the revised mass?",
            ):
                with self.subTest(text=text):
                    self.assertIn("?", s.reply(text))
                    self.assertIs(s.last, previous)
                    self.assertIsNone(s.pending)
            fallback.assert_not_called()

    def test_shared_amounts_and_retractions(self):
        s = self.chat
        for text, expected in [
            ("Electric force if the charges are a third farther apart?", Fraction(9, 16)),
            ("I shaved a quarter off my time. How does my average speed change?", Fraction(4, 3)),
            ("What happens to speed if I cut my time to 25%?", 4),
            ("What happens to speed if I cut my time by 25%?", Fraction(4, 3)),
            ("What happens to density if I reduce mass by 25% of the original mass?", Fraction(3, 4)),
            ("How does density change if I keep the volume fixed and double the mass?", 2),
            ("I could triple mass and halve volume. I only did the second of those. How does density change?", 2),
            ("What happens to kinetic energy if I double distance and triple time?", Fraction(4, 9)),
            ("If mass goes from 80 to 100. What happens to density?", Fraction(5, 4)),
        ]:
            with self.subTest(text=text):
                s.reply("reset")
                answer = s.reply(text)
                self.assertIn("Rules —", answer)
                self.assertIn("Tiny —", answer)
                self.assertEqual(s.steps[-1].factor, expected, answer)

    def test_malformed_or_uncertain(self):
        s = self.chat
        for text in ("Either mass or volume doubles. How does density change?",
                     "How does speed change with -5% more time?",
                     "What if mass goes from 0 to 1 for density?",
                     "If I halve the mass and volume changes a bit what happens to density?",
                     "If time drops 120% what happens to speed?",
                     "If mass goes up by 1/0 what happens to density?",
                     "x" * 601):
            with self.subTest(text=text):
                self.assertTrue(s.reply(text))
                self.assertIsNone(s.pending)
                self.assertFalse(s.steps)

    def test_conflicting_plans_and_one_turn_confirmations(self):
        s = self.chat
        question = "If mass doubles and volume triples what happens to density?"
        class Swapped:
            @staticmethod
            def bind(tokens):
                links = natural_rules.bind(tokens)
                return dict(zip(links, reversed(list(links.values()))))

        s.model = Swapped
        self.assertIn("rules/tiny/neither", s.reply(question))
        self.assertIsNone(s.last)
        self.assertIn("2/3", s.reply("rules"))
        self.assertIn("rules/tiny/neither", s.reply(question))
        self.assertIn("3/2", s.reply("tiny"))
        s.model = unittest.mock.Mock()
        s.model.bind.return_value = {}
        self.assertIn("yes/no", s.reply(question))
        self.assertEqual(s.steps[-1].factor, Fraction(3, 2))
        s.reply("why")
        self.assertIn("no pending", s.reply("yes"))
        self.assertIn("yes/no", s.reply(question))
        self.assertIn("2/3", s.reply("yes"))

    def test_assist_is_opt_in_and_never_direct(self):
        question = "I covered six miles instead of three in just as many minutes. Am I faster?"
        with patch("scale_assist.propose", return_value=Reading("speed", {"distance": Fraction(2)})) as ask:
            self.chat.reply(question)
            ask.assert_not_called()
            self.chat.assist = True
            self.chat.reply("Either mass or volume doubles. How does density change?")
            ask.assert_not_called()
            self.assertIn("Qwen", self.chat.reply(question))
            self.assertFalse(self.chat.steps)
            self.assertIn("speed doubles", self.chat.reply("yes"))
            ask.assert_called_once()

    def test_mask_and_training_boundary(self):
        s = self.chat
        first = scan("If I double mass what happens to density?", s.lexicon, s.library)
        other = scan("If I halve time what happens to speed?", s.lexicon, s.library)
        self.assertEqual(first.tokens, other.tokens)
        self.assertNotEqual(first.names, other.names)
        self.assertNotEqual(first.factors, other.factors)
        self.assertEqual(sum(p.numel() for p in natural_model.Binder().parameters()), 19569)

    def test_paired_answers_distinguish_repeatable_and_isolated_wins(self):
        rows = [dict(id=k, changes={"mass": 2} if k != "unclear" else {})
                for k in ("win", "loss", "isolated", "both", "unclear")]
        policies = {
            name: {"rows": {r["id"]: {"outcome": "correct" if r["id"] in solved else "miss"}
                            for r in rows}}
            for name, solved in (
                ("symbolic", {"loss", "both"}), ("11", {"win", "both", "isolated", "unclear"}),
                ("23", {"win", "both", "unclear"}), ("47", {"win", "both", "unclear"}))}
        self.assertEqual(benchmark.paired_answers(rows, policies), (["win"], ["loss"], {"isolated": [11]}))

    def test_frozen_comparisons_still_match_the_questions(self):
        out = io.StringIO()
        with redirect_stdout(out):
            benchmark.show_saved()
        for expected in ("natural_first", "natural_transfer", "a29", "c21", "c25"):
            self.assertIn(expected, out.getvalue())
        self.assertEqual(out.getvalue().count("All tiny runs right, symbolic did not solve: none"), 2)
        self.assertIn("a29 (seed 47), a30 (seed 23)", out.getvalue())
        self.assertIn("a28, b07, b10", out.getvalue())
        self.assertIn("c21, c22", out.getvalue())
        rows, _ = benchmark.examples()
        scores = benchmark.evaluate(natural_rules.bind, rows, {}, self.chat)
        summary = benchmark.summarize(rows, scores)["total"]
        self.assertEqual(summary.get("wrong", 0), 0)
        self.assertGreaterEqual(summary["correct"], 25)
        self.assertEqual(summary["decline"], 8)

    @unittest.skipUnless(natural_model.WEIGHTS.is_file(), "run the local chat to train the reader")
    def test_two_turn_development_dialogues_with_local_weights(self):
        s = Conversation(natural_model.load())
        dialogues = json.loads((HERE / "natural_dialogues.json").read_text(encoding="utf-8"))
        self.assertEqual(len(dialogues), 12)
        for example in dialogues:
            s.reply("reset")
            for turn in example["turns"]:
                with self.subTest(question=turn["question"]):
                    previous = s.steps
                    answer = s.reply(turn["question"])
                    self.assertIsNot(s.steps, previous, answer)
                    self.assertEqual(s.last.output, example["output"])
                    self.assertEqual(s.last.changes, {k: Fraction(v) for k, v in turn["changes"].items()})
