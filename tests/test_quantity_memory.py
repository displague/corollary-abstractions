"""Conversation controls for quantity memory."""

from fractions import Fraction
import unittest

from experiments.quantity_memory import QuantityMemory, Record


ABILITY = "I'm a distance runner that can run 20 miles per day."
TRIP = "I've been running for 3 days, how far have I travelled?"


class QuantityMemoryTests(unittest.TestCase):
    def setUp(self):
        self.chat = QuantityMemory()

    def test_return_to_the_original_example(self):
        chat = self.chat
        self.assertIn("20 miles per day", chat.reply(ABILITY))
        estimate = chat.reply(TRIP)
        self.assertIn("If", estimate)
        self.assertIn("60 miles", estimate)
        self.assertIn("can do", chat.why())
        self.assertTrue(chat.pending)
        for message in (
            "I ran twice as far and took 50% more time. How did my average speed change?",
            "Would that also work for density?",
            "yes",
        ):
            self.assertIsNone(chat.reply(message))
            self.assertFalse(chat.pending)
        self.assertEqual(estimate, chat.reply("what about my distance?"))
        self.assertIn("That's 60 miles", chat.reply("yes"))
        self.assertIn("60 miles", chat.why())
        self.assertIn("If", chat.reply("Actually, make that four days."))

    def test_projection_is_pure(self):
        chat = self.chat
        self.assertIsNone(chat.scaled(Fraction(2)))
        chat.reply(ABILITY)
        chat.reply(TRIP)
        before = chat.summary(), chat.why(), chat.pending
        answer = chat.scaled(Fraction(3, 2))
        self.assertIn("Assuming", answer)
        self.assertIn("90 miles", answer)
        self.assertEqual(before, (chat.summary(), chat.why(), chat.pending))
        chat.reply("Yes")
        self.assertIn("120 miles", chat.scaled(Fraction(2)))
        self.assertNotIn("Assuming", chat.scaled(Fraction(2)))

    def test_missing_rate_and_rejected_guess(self):
        chat = self.chat
        self.assertIn("average", chat.reply(TRIP))
        self.assertIn("60 miles", chat.reply("20 miles a day"))
        self.assertIn("actually", chat.reply("no"))
        self.assertIsNone(chat.scaled(Fraction(2)))
        self.assertIn("That's 45 miles", chat.reply("15 miles daily"))
        self.assertNotIn("20 miles", chat.summary())

    def test_goals_and_counterfactuals(self):
        chat = self.chat
        self.assertIn("goal", chat.reply("I aim to walk five miles a day"))
        original = chat.summary()
        self.assertIn("35 miles", chat.reply("How far could I cover in a week?"))
        self.assertEqual(chat.summary(), original)
        self.assertFalse(chat.pending)
        self.assertIn("How long", chat.reply("What's my distance?"))
        self.assertIn("10 miles", chat.reply("two days"))
        self.assertIn("goal", chat.why())
        chat.interrupt()
        self.assertIsNone(chat.reply("yes"))

    def test_decimal_correction_keeps_its_decimal_point(self):
        chat = self.chat
        chat.reply("I can walk 6 miles per day")
        chat.reply("I walked for 3 days")
        chat.reply("No")
        self.assertIn("That's 3/2 miles", chat.reply(".5 miles per day"))

    def test_projected_and_questioned_intervals_keep_the_report(self):
        chat = self.chat
        actual = chat.reply("I walked 6 miles per day for 2 days")
        self.assertIn("That's 12 miles", actual)
        original = chat.summary()
        for future in (
            "I hope to walk for 5 days",
            "I can walk for 5 days",
            "I'm going to walk for five days.",
            "I'll walk for 5 days.",
            "I walked 8 miles per day for 2 days?",
        ):
            with self.subTest(future):
                self.assertIn("would", chat.reply(future))
                self.assertEqual(original, chat.summary())
                self.assertEqual(actual, chat.reply("How far did I walk?"))

    def test_combined_question_is_a_projection(self):
        chat = self.chat
        response = chat.reply("I usually cycle 12 km a day. How far would I go in 5 days?")
        self.assertIn("would be 60 km", response)
        self.assertNotIn("5 days", chat.summary())
        self.assertFalse(chat.pending)
        self.assertIsNone(chat.reply("I usually cycle 12 km a day. How far would I go with gas?"))

    def test_inconsistent_question_does_not_change_the_report(self):
        chat = self.chat
        chat.reply("I walked 6 miles per day for 2 days")
        original = chat.summary()
        for message in (
            "How many pages did I walk?",
            "I walked for 5 days, how many pages in total?",
            "I walked for 5 days, how many pages did I read?",
            "I read 5 pages per hour for 3 hours, how far in total?",
        ):
            with self.subTest(message):
                self.assertIn("Which activity", chat.reply(message))
                self.assertEqual(original, chat.summary())
        self.assertIn("12 miles", chat.reply("What is my total?"))

    def test_time_and_topic_scope(self):
        chat = self.chat
        self.assertIn("That's 18 miles", chat.reply("I cycled at 12 mph for 90 minutes"))
        self.assertIn("If", chat.reply("I read 12 pages per hour for half an hour"))
        self.assertIn("6 pages", chat.why())
        self.assertIn("12 pages", chat.scaled(Fraction(2)))
        self.assertIn("36 miles", chat.scaled(Fraction(2), distance_only=True))
        self.assertIn("18 miles", chat.reply("what about my distance?"))
        self.assertIn("15/2 km", chat.reply("I walked 2.5 km a day for three days"))
        self.assertIn("Which activity", chat.reply("What was my distance?"))
        self.assertIsNone(chat.scaled(Fraction(2), distance_only=True))
        self.assertIn("18 miles", chat.reply("How far did I cycle?"))

    def test_reject_unlicensed_updates(self):
        chat = self.chat
        chat.reply(ABILITY)
        before = chat.summary()
        for message in (
            "My friend ran 7 miles per day",
            "I didn't run 8 miles per day",
            "I run -8 miles per day",
            "I run 0 miles per day",
            "I run 1/0 miles per day",
            "I run 3 miles per day and walk 2 miles per day",
            "I ran 10 pages per hour",
            "I ran for 2 hours",
            "I ran for three days, how many pages did I read?",
        ):
            with self.subTest(message):
                chat.reply(message)
                self.assertEqual(before, chat.summary())

    def test_no_presumption_of_a_run(self):
        self.assertEqual("", self.chat.summary())
        self.assertEqual("", self.chat.why())
        self.assertIsNone(self.chat.reply("I'm a runner"))
        self.assertIsNone(self.chat.reply("How far have I travelled?"))
        self.assertIsNone(self.chat.reply("three days"))
        self.assertIn("That's 60 miles", self.chat.reply(
            "I ran 20 miles per day for 3 days. How far did I go?"))

    def test_missing_unit_clarification_stays_with_the_requested_activity(self):
        chat = self.chat
        chat.reply("I ran 6 miles daily for 3 days")
        chat.reply("I rode 7 miles daily for 3 days")
        self.assertIn("How many days", chat.reply("I ran for 2 hours"))
        self.assertIn("12 miles", chat.reply("two days"))
        self.assertIn("21 miles", chat.reply("How far did I ride?"))
        self.assertIn("How many hours", chat.reply("I ran at 5 mph"))
        self.assertIn("10 miles", chat.reply("two hours"))

    def test_confirmation_is_local_to_an_activity(self):
        chat = self.chat
        chat.reply("I ran 6 miles daily for 3 days")
        chat.reply("I can walk 5 miles per day")
        chat.reply("I walked for 3 days")
        self.assertTrue(chat.pending)
        self.assertIn("If", chat.reply("I ran 9 miles a day"))

    def test_question_is_not_a_confirmation(self):
        chat = self.chat
        chat.reply(ABILITY)
        chat.reply(TRIP)
        before = chat.summary()
        self.assertIn("would be 24 miles", chat.reply("8 miles a day?"))
        self.assertEqual(before, chat.summary())
        chat.reply("What about my distance?")
        self.assertIsNone(chat.reply("yes?"))
        self.assertEqual(before, chat.summary())

    def test_rejected_reading_estimate_stays_unknown(self):
        chat = self.chat
        chat.reply("I usually read 18 pages an hour.")
        answer = chat.reply("This morning I read for half an hour. How much did I get through?")
        self.assertIn("If", answer)
        self.assertIn("9 pages", answer)
        self.assertIn("half an hour", answer)
        self.assertIn("don't know", chat.reply("No, I went slower than usual."))
        self.assertFalse(chat.pending)
        self.assertIsNone(chat.scaled(Fraction(3)))
        for question in ("How many pages can you say I actually read?",
                         "How many pages did I really read?", "What's my page count?"):
            answer = chat.reply(question)
            self.assertIn("don't know", answer)
            self.assertNotIn("9 pages", answer + chat.why())
        self.assertIn("That's 6 pages", chat.reply("12 pages an hour"))

    def test_qualified_rejections_apply_only_to_an_active_estimate(self):
        for refusal in ("No, I walked faster than usual.", "I went more slowly.",
                        "I didn't keep that pace."):
            with self.subTest(refusal):
                chat = QuantityMemory()
                chat.reply("I normally walk 4 miles an hour")
                estimate = chat.reply("Yesterday, I walked for 30 minutes. How far did I go?")
                self.assertIn("2 miles", estimate)
                self.assertIn("don't know", chat.reply(refusal))
                self.assertNotIn("2 miles", chat.reply("How far did I actually walk?"))
                self.assertIn("That's 3 miles", chat.reply("6 mph"))

    def test_return_to_a_specific_trip_and_explain_clock_conversion(self):
        chat = self.chat
        chat.reply("I cycled at 16 km per hour for 45 minutes.")
        self.assertIsNone(chat.reply(
            "Switching gears, if I double a circle's radius, what happens to its area?"))
        self.assertIn("12 km", chat.reply("Back to the bike ride. How far did I go?"))
        for term in ("16 km per hour", "45 minutes", "3/4 of an hour", "12 km"):
            self.assertIn(term, chat.why())
        chat.reply("I walked at 3 mph for 90 minutes.")
        self.assertIn("3/2 hours", chat.why())
        self.assertIn("12 km", chat.reply("Returning to my cycling, how far did I get?"))
        self.assertIn("9/2 miles", chat.reply("Back to my walk. What was my distance?"))

    def test_calendar_conversion_explanation(self):
        chat = self.chat
        self.assertIn("40 miles", chat.reply("I ran 20 miles a week for 14 days"))
        for term in ("14 days", "2 weeks", "40 miles"):
            self.assertIn(term, chat.why())
        chat.reply("I read 10 pages a day for 7 days.")
        self.assertIn("70 pages", chat.why())
        chat.reply("I read 1/0 pages per day.")
        self.assertEqual("", chat.why())

    def test_decline_other_people_and_unrelated_additions(self):
        for message in (
            "No, I cycled slower than usual.", "No, my aunt read more slowly.",
            "This evening my friend read for an hour. How much did I get through?",
            "This morning I read for two hours and walked home. How much did I get through?",
            "Back to my sister's bike ride. How far did I go?",
            "Back to my reading. How many pages did they read?",
            "Back to my reading. I read 12 pages per hour for two hours.",
            "Back to the walk. How far did I get?",
            "How much did I pay?", "How much?", "I didn't keep that pace at the office.",
        ):
            with self.subTest(message):
                chat = QuantityMemory()
                chat.reply("I normally read 15 pages an hour")
                chat.reply("I read for 2 hours")
                original = chat.summary()
                self.assertIsNone(chat.reply(message))
                self.assertEqual(original, chat.summary())
                self.assertIsNone(chat.reply("I went slower than usual."))

    def test_current_is_the_last_stored_activity(self):
        chat = self.chat
        self.assertEqual((None, Record()), chat.current())
        chat.reply("I walked at 3 mph for 40 minutes")
        topic, record = chat.current()
        self.assertEqual("walking", topic)
        self.assertEqual(40, record.span.value)
        self.assertTrue(record.confirmed)
        before = chat.summary()
        chat.reply("If I biked at 4 mph for 2 hours, how far would I go?")
        self.assertEqual((topic, record), chat.current())
        self.assertEqual(before, chat.summary())
        self.assertIsNone(chat.reply("yes"))

    def test_new_dated_rate_does_not_answer_a_previous_question(self):
        for state in ("pending", "confirmed", "disputed"):
            with self.subTest(state):
                chat = QuantityMemory()
                chat.reply("I can drive 50 mph.")
                chat.reply("Today I drove for 2 hours.")
                if state != "pending":
                    chat.reply("yes" if state == "confirmed" else "no")
                before = chat.current()
                self.assertIn("How long", chat.reply("Yesterday I drove 30 mph."))
                self.assertEqual(before, chat.current())
                self.assertFalse(chat.pending)
                self.assertIn("30 miles in 1 hour", chat.reply("one hour"))

    def test_new_dated_duration_does_not_reuse_a_dated_rate(self):
        chat = self.chat
        chat.reply("Yesterday I read 16 pages per hour for 3 hours.")
        self.assertIn("average", chat.reply("This morning I read for one hour."))
        self.assertNotIn("16 pages", chat.why())
