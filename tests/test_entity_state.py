"""Stateful identity, independent of a particular model checkpoint."""

from fractions import Fraction
import importlib.util
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

from entity_state import Episode, without
from identity_probe import audit


class IdentityTests(unittest.TestCase):
    def test_episode_scope_and_remapping(self):
        one, two = Episode(), Episode()
        for e in (one, two):
            e.observe(("x", None, "y"), (1, 0, 2))
            e.accept({"x": 3, "y": 4})
        x, y = one.resolve("x"), one.resolve("y")
        self.assertNotEqual(x, two.resolve("x"))
        with self.assertRaises(ValueError):
            without(two.changes, x)
        snapshot = one.history
        one.observe(("y", "x"), (9, 10))
        self.assertEqual([event.ref for event in one.history[-2:]], [y, x])
        self.assertEqual(one.named, {"x": 3, "y": 4})
        one.accept(one.preview_withdrawal(x))
        self.assertEqual(one.history[:len(snapshot)], snapshot)
        self.assertEqual(one.history[-1].kind, "withdraw")
        self.assertEqual(one.changes, {y: 4})
        with self.assertRaises(ValueError):
            one.preview_withdrawal(x)
        one.accept({"y": 5, "x": 2})
        self.assertEqual(one.changes, {x: 2, y: 5})

    def test_invalid_calibration_has_no_side_effect(self):
        ep = Episode()
        for mapping in (("x", "x"), ("x",)):
            with self.assertRaises(ValueError):
                ep.observe(mapping, (3, 2))
            self.assertIsNone(ep.resolve("x"))
            self.assertFalse(ep.history)
        with self.assertRaises(ValueError):
            Episode([1, 1])

    def test_balanced_null_controls(self):
        for counts in audit().values():
            self.assertEqual(counts, dict(resolved=32, complete_pairs=16, first=16, last=16,
                                          equality=32, swapped=0, unclear=16, asked=16,
                                          stale_port_errors=16))


@unittest.skipUnless(importlib.util.find_spec("torch"), "chat requires PyTorch")
class DialogueTests(unittest.TestCase):
    def setUp(self):
        import natural_rules
        from natural_chat import Conversation
        self.chat = Conversation(natural_rules, compare=True)
        self.chat.reply("What happens to kinetic energy if mass triples and speed doubles?")
        self.assertEqual(self.chat.steps[-1].factor, 12)

    def test_retract_either_half_without_repeating_the_question(self):
        s = self.chat
        mass = s.episode.resolve("mass")
        self.assertIn("quadruples", s.reply("Actually, scratch the part about the mass and leave that as it was."))
        self.assertEqual(s.episode.named, {"speed": 2})
        self.assertIn("kinetic_energy", s.reply("Why?"))
        s.reply("What if the mass also triples?")
        self.assertEqual(s.episode.resolve("mass"), mass)
        self.assertIn("triples", s.reply("Could you undo the change to speed?"))
        self.assertEqual(s.last.changes, {"mass": 3})
        self.assertIn("stays the same", s.reply("Undo it."))
        self.assertEqual(s.episode.named, {})
        self.assertEqual(s.episode.history[-1].kind, "withdraw")
        self.assertEqual(s.last.changes, {})
        self.assertIn("Which input", s.reply("Actually, double it"))
        self.assertFalse(s.episode.named)

    def test_restore_previous_level(self):
        s = self.chat
        self.assertIn("triples", s.reply("Sorry, put the speed back to its original value."))
        self.assertIn("stays the same", s.reply("On second thought, keep the original mass."))
        self.assertFalse(s.last.changes)

    def test_direction_and_amount_are_not_discarded(self):
        s = self.chat
        before = s.episode.history
        self.assertIn("Which change", s.reply("Undo the decrease in speed"))
        self.assertEqual(s.episode.history, before)
        s.reply("Drop the speed by 20%")
        self.assertEqual(s.steps[-1].factor, Fraction(48, 25))
        self.assertIn("triples", s.reply("Undo the decrease in speed"))
        s.reply("Undo mass")
        self.assertIn("no changes", s.reply("What about molarity?"))
        self.assertFalse(s.episode.named)

    def test_pronoun_after_pending_offer(self):
        from scale_reader import Reading
        s = self.chat
        s.reply("What happens to density if mass triples?")
        s.pending = Reading("density", {"volume": Fraction(2)})
        self.assertIn("Which change", s.reply("Undo that"))
        self.assertEqual(s.episode.named, {"mass": 3})
        self.assertIn("stays the same", s.reply("Mass"))

    def test_withdraw_by_factor_requires_a_unique_match(self):
        s = self.chat
        self.assertIn("quadruples", s.reply("Sorry, scratch the bit about tripling it."))
        s.reply("What happens to density if mass doubles and volume doubles?")
        original = s.episode.history
        self.assertIn("Which change", s.reply("Forget the doubling"))
        self.assertEqual(s.episode.history, original)
        self.assertIn("doubles", s.reply("I meant the volume, please"))

    def test_specific_question_after_contradiction(self):
        s = self.chat
        self.assertIn("Which change", s.reply("Undo the decrease in speed"))
        self.assertIn("triples", s.reply("I meant the speed"))
        self.assertIn("stays the same", s.reply("Could we go back to the original mass?"))

    def test_complete_questions_keep_their_own_amounts(self):
        s = self.chat
        s.reply("Scratch the extra mass. What does doubling the speed do on its own?")
        self.assertEqual(s.episode.named, {"speed": 2})
        s.reply("What happens to density if only one thing changes and mass doubles?")
        self.assertEqual(s.last.output, "density")
        self.assertEqual(s.last.changes, {"mass": 2})

    def test_only_one_changed_and_named_unchanged(self):
        s = self.chat
        self.assertIn("quadruples", s.reply("Sorry, only the speed changed."))
        self.assertIn("stays the same", s.reply("Wait, my speed hasn’t changed."))
        self.assertFalse(s.episode.named)

    def test_one_of_them_is_not_a_name(self):
        s = self.chat
        old = s.episode.history
        self.assertIn("Which change", s.reply("Can we redo it with one of them held constant?"))
        self.assertEqual(old, s.episode.history)
        self.assertIn("triples", s.reply("Speed"))

    def test_conflicting_followups_never_commit_a_partial_plan(self):
        s = self.chat
        for text in (
            "Scratch the tripling. What happens if I quadruple speed?",
            "Undo the doubling of speed. What do I get?",
            "One of the changes is wrong. Mass doubled and speed tripled.",
            "Only one thing changed. I said speed doubled and mass tripled, but one is wrong.",
            "Only one thing changed. Undo the doubling of speed.",
            "Only one thing changed. I said speed doubled by mistake.",
        ):
            with self.subTest(text=text):
                before = s.episode.history
                self.assertIn("?", s.reply(text))
                self.assertEqual(s.episode.history, before)
                self.assertEqual(s.steps[-1].factor, 12)
                s.reply("neither")

    def test_writer_samples_are_regressions(self):
        import json
        import natural_rules
        from natural_chat import Conversation
        from withdrawal_check import HERE, judge
        for filename, solved in (("withdrawals", {3, 4, 9, 10, 12}),
                                 ("withdrawals_second", {4, 6, 7, 12})):
            items = json.loads((HERE / f"{filename}.json").read_bytes())
            self.assertEqual(len(items), 12)
            for row in items:
                with self.subTest(sample=filename, number=row[0]):
                    number, result, reply = judge(Conversation(natural_rules, recover=False), row)
                    expected = "asked" if row[2] is None else "right" if number in solved else "miss"
                    self.assertEqual(result, expected, reply)

    def test_preview_is_reversible_and_preserves_the_accepted_identity(self):
        s = self.chat
        old, history = s.last, s.episode.history
        speed = s.episode.resolve("speed")
        for answer in ("no", "yes"):
            question = s.reply("Wait, it's still going just as fast as before.")
            self.assertIn("put speed back", question)
            self.assertIn("keep mass at 3", question)
            self.assertIs(s.last, old)
            self.assertEqual(history, s.episode.history)
            s.reply(answer)
        self.assertEqual(s.steps[-1].factor, 3)
        self.assertEqual(s.last.changes, {"mass": 3})
        self.assertEqual(s.episode.history[-1].ref, speed)
        self.assertEqual(s.episode.history[-1].kind, "withdraw")

    def test_a_new_turn_clears_the_offer_and_questions_are_not_edits(self):
        s = self.chat
        s.reply("Wait, it's still going just as fast as before.")
        for text in ("What was the original mass?", "Why is the speed the same?",
                     "Leave both the same", "Don't undo the change to speed"):
            s.reply(text)
            self.assertIsNone(s.pending, text)
            self.assertIn("no pending", s.reply("yes"))
            self.assertEqual(s.steps[-1].factor, 12)

    def test_conditional_question_does_not_negate_the_inputs(self):
        s = self.chat
        s.reply("If a rectangle's length is increased by 20% and its width is reduced by 20%, "
                "does the area even out? If it doesn't, how far off is it?")
        self.assertEqual(s.steps[-1].factor, Fraction(24, 25))
        self.assertEqual(s.episode.named, {"length": Fraction(6, 5), "width": Fraction(4, 5)})

    def test_revised_base_and_conflicting_restoration_need_clarification(self):
        s = self.chat
        old = s.last
        for text in ("Cut the new mass in half and leave speed alone",
                     "Double that revised speed",
                     "Keep mass doubled but go back to the original speed",
                     "Return to the original speed and original mass"):
            self.assertIn("?", s.reply(text))
            self.assertIs(s.last, old)
            self.assertIsNone(s.pending)

    def test_just_repeating_one_amount_can_exclude_the_other(self):
        s = self.chat
        s.reply("Call mass payload")
        for phrase in ("What if we just tripled the payload?", "Suppose I just triple mass"):
            reply = s.reply(phrase)
            self.assertIn("put speed back", reply)
            self.assertEqual(s.steps[-1].factor, 12)
            s.reply("no")
        s.reply("What if we just doubled speed?")
        self.assertIn("quadruples", s.reply("yes"))
        self.assertEqual(s.last.changes, {"speed": 2})

    def test_just_with_a_different_factor_is_not_a_repeat(self):
        s = self.chat
        s.reply("What if we just doubled the mass?")
        self.assertIsNone(s.pending)
        self.assertEqual(s.last.changes["mass"], 2)

    def test_restored_and_exclusive_clauses_get_the_same_preview(self):
        s = self.chat
        s.reply("Call the mass payload")
        for text in ("All we did was double speed",
                     "Keep speed doubled but go back to the original payload",
                     "Just double speed. Ignore what I said about tripling payload"):
            self.assertIn("put mass back", s.reply(text))
            self.assertEqual(s.steps[-1].factor, 12)
            self.assertEqual(s.pending.changes, {"speed": 2})
            s.reply("no")

    def test_guard_protects_the_full_plan_on_inspected_turns(self):
        from compare_revisions import cases, chat
        import natural_rules
        from natural_chat import Conversation
        for key, text, target, start in cases():
            if key in {"c1", "c8", "c16", "d12", "d23"}:
                result, _ = chat(Conversation(natural_rules), text, target, start)
                self.assertEqual(result, "miss" if key in {"c1", "c16"} else "confirmed", key)

    def test_original_is_also_a_multiplier_base_and_can_refer_to_a_new_output(self):
        s = self.chat
        start = "What happens to speed if distance triples and time doubles?"
        s.reply(start)
        s.reply("Tell me the original distance")
        self.assertIsNone(s.pending)
        s.reply("What happens if I increase the original distance by a third?")
        self.assertEqual(s.steps[-1].factor, Fraction(2, 3))
        s.reply(start)
        s.reply("What happens to kinetic energy if I triple distance and keep the original time?")
        self.assertIsNone(s.pending)
        self.assertEqual(s.last.output, "kinetic energy")
        self.assertEqual(s.steps[-1].factor, 9)

    def test_unresolved_asks_and_alias_reuses_reference(self):
        s = self.chat
        history = s.episode.history
        for text in ("Undo that", "Drop either one", "Forget the time", "Scratch mass and speed"):
            self.assertIn("Which change", s.reply(text))
            self.assertEqual(s.episode.history, history)
            self.assertEqual(s.steps[-1].factor, 12)
        self.assertIn("triples", s.reply("The speed"))
        old = s.episode.resolve("mass")
        s.reply("Call mass payload")
        self.assertIn("stays the same", s.reply("Drop the payload"))
        self.assertEqual(old, s.episode.history[-1].ref)
        s.reply("Reset")
        self.assertFalse(s.episode.history)
        self.assertIsNone(s.episode.resolve("mass"))

    def test_new_question_and_transfer_are_fresh_namespaces(self):
        s = self.chat
        old = s.episode.resolve("mass")
        s.reply("What happens to density if mass doubles and volume triples?")
        self.assertNotEqual(s.episode.resolve("mass"), old)
        vol = s.episode.resolve("volume")
        s.reply("What about molarity?")
        self.assertNotEqual(s.episode.resolve("volume"), vol)
        s.reply("Leave volume as it was after all.")
        self.assertEqual(s.steps[-1].factor, Fraction(2))
