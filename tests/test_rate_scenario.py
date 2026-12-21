"""Project a schedule, revise it and distinguish it from a reported trip."""

from fractions import Fraction
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from dialogue import Chat  # noqa: E402
from quantity_memory import Rate, Span  # noqa: E402
from rate_scenario import Schedule  # noqa: E402


WALK = [
    "If I walk 50 miles per day, how far could I walk in 50 days?",
    "What If I took a break every 3rd day?",
    "ok, scratch that. What if I only travel at half pace.",
    "ok. what if I only walk half as many days?",
]


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.chat = Chat(weights=ROOT / "not-installed.pt")
        self.say = self.chat.reply

    def check_plan(self, rate, span, off, amount):
        plan = self.chat.scenario.current
        self.assertEqual((rate, span, off, amount),
                         (plan.rate.value, plan.span.value, plan.days_off(), plan.amount()))

    @patch("local_dialogue.respond", side_effect=AssertionError("unnecessary generation"))
    def test_edit_the_plan_without_any_model(self, generate):
        self.say("local on")
        self.say("I'm Casey.")
        self.say("yes")
        self.assertIn("2500 miles", self.say(WALK[0]))
        self.check_plan(50, 50, 0, 2500)
        rest = self.say(WALK[1])
        for fact in ("16 days off", "34 active days", "1700 miles"):
            self.assertIn(fact, rest)
        self.assertIn("50 − 16 = 34", self.say("Why?"))
        self.check_plan(50, 50, 16, 1700)
        half = self.say(WALK[2])
        self.assertIn("1250 miles", half)
        self.assertIn("same amount of time", half)
        self.check_plan(25, 50, 0, 1250)
        days = self.say(WALK[3])
        self.assertLess(days.index("625 miles"), days.index("1250 miles"))
        self.check_plan(25, 25, 0, 625)
        self.assertIn("25 miles per day for 25 days", self.say("Why?"))
        self.assertIn("Casey", self.say("What's my name?"))
        self.assertNotIn("miles", self.say("What do you know about me?"))
        self.assertIn("1250 miles", self.say("Back to the original pace."))
        self.check_plan(50, 25, 0, 1250)
        self.assertIn("don't have", self.say("How far did I walk?"))
        self.assertIn("hypothetical", self.say("How many miles did I actually walk?"))
        generate.assert_not_called()

    def test_report_is_untouched_even_when_the_rate_is_omitted(self):
        self.say("I walked 4 miles per day for 3 days.")
        old = self.chat.rates.current()
        self.say(WALK[0])
        self.say(WALK[1])
        for question in ("How far could I walk in 15 days?",
                         "What if I walk for 15 days, how far could I walk?", "How far would I go?"):
            self.assertIn("500 miles", self.say(question))
            self.check_plan(50, 15, 5, 500)
        self.say("no breaks")
        for question in ("Actually, 10 days.", "I meant 10 days.", "Make that 10 days.",
                         "No I meant 10 days.", "No make that 10 days."):
            self.assertIn("500 miles", self.say(question))
        self.assertIn("200 miles", self.say("Actually, make that 20 miles per day for 10 days."))
        self.assertIs(old[1], self.chat.rates.current()[1])
        self.assertIn("12 miles", self.say("How far did I walk?"))
        self.assertIsNone(self.chat.scenario)

    def test_undo_is_atomic_and_does_not_reach_into_other_examples(self):
        self.say("I walked 4 miles per day for 3 days.")
        self.say("If distance doubles and time triples, what happens to speed?")
        self.say(WALK[0])
        self.say(WALK[1])
        self.assertIn("1700 miles", self.say("How far would that be?"))
        original = list(self.chat.scenario.history)
        for bad in ("Scratch that. What if I flew instead?", "What if I walk for 0 days?",
                    "Actually, I meant 1/0 days.", "Scratch that. What if I rest every 0 days?",
                    "What if I rested every 2rd day?", "What if I took a 5-minute break every day?"):
            with self.subTest(bad):
                self.say(bad)
                self.assertEqual(self.chat.scenario.history, original)
        self.assertIn("2500 miles", self.say("scratch that"))
        self.assertIn("2500 miles", self.say("undo"))
        self.assertEqual(self.chat.scale.last.changes, {"distance": 2, "time": 3})
        self.say("What happens to force if mass doubles?")
        self.assertIsNone(self.chat.scenario)
        self.assertIn("Removed", self.say("scratch that"))
        self.assertEqual(self.chat.scale.last.changes, {})

    def test_new_rate_and_span_start_a_fresh_plan(self):
        self.say(WALK[0])
        self.say(WALK[1])
        self.assertIn("300 miles", self.say(WALK[0].replace("50 miles", "20 miles").replace("50 days", "15 days")))
        self.check_plan(20, 15, 0, 300)
        self.assertEqual(len(self.chat.scenario.history), 1)
        self.say("reset")
        self.assertIsNone(self.chat.scenario)
        self.assertNotIn("300 miles", self.say("What is the plan?"))

    def test_periodic_breaks_agree_with_an_independent_daily_calendar(self):
        rate = Rate(Fraction(7, 2), "mile", "day", "estimate")
        for n in range(1, 101):
            for every in range(1, 13):
                schedule = Schedule(rate, Span(Fraction(n), "day"), every)
                active = sum(day % every != 0 for day in range(1, n + 1))
                self.assertEqual(schedule.amount(), active * rate.value)
                self.assertEqual(schedule.days_off(), n - active)

    def test_paraphrases_and_undo_on_another_activity(self):
        for question in ("And if I took every fourth day off?", "Suppose I rested every 4th day.",
                         "What if I skip every fourth day?", "How about taking a day off every four days?"):
            with self.subTest(question):
                self.say("If I cycle 12 km a day for two weeks, how far would I go?")
                self.assertIn("132 km", self.say(question))
                self.check_plan(12, 2, 3, 132)
                self.assertIn("168 km", self.say("undo that"))
        self.say("What if I walk for half as many days?")
        self.check_plan(12, 2, 0, 168)

    def test_repeat_factor_and_original_rate_differ(self):
        self.say(WALK[0])
        self.say("At half the pace")
        self.say("And at half my usual pace?")
        self.check_plan(25, 50, 0, 1250)
        self.say("What if I walk at half the current pace?")
        self.check_plan(Fraction(25, 2), 50, 0, 625)
        self.say("What if I go twice as fast?")
        self.check_plan(25, 50, 0, 1250)

    def test_pages_stay_separate_from_travel(self):
        self.say("I can read 20 pages a day.")
        self.say("How many pages could I read in two weeks?")
        self.assertNotIn("pages", self.say("What if I travel at half pace?"))
        self.assertIn("140 pages", self.say("And if I take every other day off?"))
        self.check_plan(20, 2, 7, 140)
        self.assertIn("70 pages", self.say("What if I halve my rate?"))
        self.assertNotIn("weeks", self.chat.rates.summary())

    def test_weekly_rate_does_not_license_days_off(self):
        self.say("If I walk 70 miles per week for 28 days, how far would I walk?")
        self.assertIn("daily rate", self.say(WALK[1]))
        self.say("What if I walk 15 miles per day?")
        self.say(WALK[1])
        self.assertIn("150 miles", self.say(WALK[3]))
        self.check_plan(15, 14, 4, 150)

    def test_half_an_odd_duration_does_not_round_the_break_count(self):
        self.say("Suppose I run 10 miles per day for 7 days.")
        self.say(WALK[1])
        self.assertIn("whole calendar days", self.say("What if I run half as many days?"))
        self.check_plan(10, 7, 2, 50)
