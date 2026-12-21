"""End-to-end session checks. No live model service or network required."""

from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from dialogue import Chat  # noqa: E402


RUN = [
    "I'm a distance runner that can run 20 miles per day.",
    "I've been running for 3 days, how far have I travelled?",
    "I ran twice as far and took 50% more time. How did my average speed change?",
    "Would that also work for density?",
    "what about my distance?",
]


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.chat = Chat(weights=ROOT / "absent.pt")
        self.say = self.chat.reply

    def test_actual_trip_is_separate_from_analogy(self):
        a, b, c, d, e = map(self.say, RUN)
        self.assertIn("20 miles per day", a)
        self.assertIn("If you averaged", b)
        self.assertIn("60 miles", b)
        self.assertIn("4/3", c)
        self.assertIn("distance to mass", d)
        self.assertIn("4/3", d)
        self.assertIn("60 miles", e)
        self.assertIn("If", e)
        self.assertIn("can do", self.say("How do you know?"))
        self.assertIn("120 miles", self.say("What would twice my distance be?"))
        self.assertIn("60 miles", self.say(RUN[-1]))
        self.assertIn("That's 60 miles", self.say("I did."))

    def test_change_rate_and_no_state_baselines(self):
        totals = []
        for rate in (20, 13, 8):
            self.say("reset")
            self.say(RUN[0].replace("20", str(rate)))
            self.say(RUN[1])
            self.say("What is density?")
            totals.append(self.say(RUN[-1]))
            self.assertIn(f"{3 * rate} miles", totals[-1])
        self.assertEqual(sum("60 miles" in x for x in totals), 1)
        self.say("reset")
        self.assertIn("average", self.say(RUN[1]))
        self.say("reset")
        self.assertNotIn("60 miles", self.say(RUN[-1]))

    def test_interruptions_expire_only_questions(self):
        self.say(RUN[0])
        self.say(RUN[1])
        self.say("What's your name?")
        self.say("Yes")
        self.assertIn("If", self.say(RUN[-1]))
        self.say("What happens to force if mass triples and acceleration doubles?")
        self.assertIn("yes/no", self.say("What if we just tripled the mass?"))
        self.say("What is speed?")
        self.assertIn("library", self.say("Why?"))
        self.say("yes")
        self.assertEqual(self.chat.scale.steps[-1].factor, 6)
        self.assertIn("60 miles", self.say(RUN[-1]))
        self.say("x" * 601)
        self.assertNotIn("60 miles", self.say("Why?"))

    def test_no_stale_projection_and_scope_total_by_activity(self):
        self.say("I drove 15 km per hour for 8 hours.")
        self.say("If distance triples and time doubles, what happens to speed?")
        self.assertIn("360 km", self.say("How far would that be?"))
        self.say("I drove 28 km per hour for 4 hours.")
        self.assertIn("112 km", self.say("How far would that be?"))
        self.say("I read 5 pages a day for a week.")
        self.say("Yes")
        self.assertIn("70 pages", self.say("What would twice my total be?"))
        self.assertIn("224 km", self.say("What would twice my distance be?"))

    def test_partial_followups_and_names_still_work(self):
        self.say("What if the length doubles?")
        self.assertIn("rectangle area doubles", self.say("rectangle area please"))
        self.assertIn("force triples", self.say("For force, mass becomes 3× as large."))
        self.assertIn("force doubles", self.say("I meant double."))
        self.assertIn("45%", self.say("Sorry, 45% more."))
        self.assertIn("Removed", self.say("Never mind mass."))
        self.assertNotIn("from .", self.say("Where were we?"))
        self.say("Call the radius reach")
        self.assertIn("9 times", self.say("What happens to circle area if I triple reach?"))
        self.say("reset")
        self.assertNotIn("reach", self.chat.scale.lexicon)
        self.assertIsNone(self.chat.scale.last)

    def test_two_people_share_only_an_explicit_interval(self):
        self.say("I walked 4 miles a day for three days.")
        self.assertIn("21 miles", self.say("My friend did 7 miles a day for the same period."))
        result = self.say("Who walked farther?")
        self.assertIn("friend did more", result)
        self.assertIn("12 miles", result)
        self.assertIn("7 miles per day", self.say("Why?"))
        self.assertIn("12 miles", self.say("How far did I walk?"))
        self.assertNotIn("21 miles", self.say("My brother ran 7 miles a day for the same period."))
        self.assertNotIn("21 miles", self.say("Who walked farther?"))
        self.say("My friend walked 2 km a day for 3 days.")
        self.assertNotIn("6 km", self.say("Who walked farther?"))
        self.say("My friend walked 2 miles a day for 3 days.")
        self.assertIn("You did more", self.say("Who walked farther?"))
        self.say("I walked 1 mile a day for 3 days.")
        self.assertNotIn("6 miles", self.say("Who walked farther?"))

    def test_corrections_and_questions_do_not_leave_a_stale_comparison(self):
        self.say("I walked 4 miles a day for three days.")
        self.say("My friend did 7 miles a day for the same stretch?!")
        self.assertNotIn("21 miles", self.say("Who walked farther?"))
        self.say("My friend did 7 miles a day for the same stretch.")
        self.say("Actually, my friend walked 2 miles a day for 3 days.")
        self.assertIn("6 miles", self.say("Who walked farther?"))
        self.say("No, my friend didn't walk 2 miles a day.")
        self.assertNotIn("6 miles", self.say("Who walked farther?"))
        self.say("Yesterday I walked 2 miles a day.")
        self.say("My friend did 1 mile a day for the same stretch.")
        self.assertNotIn("12 miles", self.say("Who walked farther?"))

    def test_unconfirmed_assumption_is_not_a_comparable_fact(self):
        self.say(RUN[0])
        self.say(RUN[1])
        self.say("My brother ran 7 miles a day for the same period.")
        self.assertNotIn("60 miles", self.say("Who ran farther?"))
        self.assertIn("If", self.say(RUN[-1]))

    def test_same_values_do_not_identify_the_same_journey(self):
        self.say("Yesterday I walked 4 miles per hour for three hours.")
        self.say("My sister did 7 miles per hour for the same period.")
        self.assertIn("21 miles", self.say("Who walked farther?"))
        self.say("Today I walked 4 miles per hour for three hours.")
        self.assertNotIn("21 miles", self.say("Who walked farther?"))

    def test_reading_rejection_and_activity_recall(self):
        self.say("I usually read 18 pages an hour.")
        self.assertIn("9 pages", self.say("This morning I read for half an hour. How much did I get through?"))
        self.say("No, I went slower than usual.")
        self.assertNotIn("9 pages", self.say("How many pages can you say I actually read?"))
        self.say("I cycled at 16 km per hour for 45 minutes.")
        self.say("If I double a circle's radius, what happens to its area?")
        self.assertIn("12 km", self.say("Back to the bike ride. How far did I go?"))
        self.assertIn("3/4", self.say("How did you work that out?"))

    def test_first_person_and_forgetting(self):
        self.say("I'm Cameron. You can call me Cam.")
        self.say("Actually, let's go with Cameron.")
        self.assertIn("Corollary", self.say("And what should I call you?"))
        self.assertIn("Cameron", self.say("Remind me what we decided to call me."))
        self.say(RUN[0])
        self.assertIn("20 miles", self.say("What do you know about me?"))
        self.assertIn("can't see", self.say("Can you tell where I am right now?"))
        self.say("reset")
        self.assertFalse(self.chat.recent)
        self.assertFalse(self.chat._memory())
        self.assertNotIn("Cameron", self.say("What's my name?"))

    @patch("local_dialogue.respond", return_value="I walked 999 miles per day.")
    def test_generated_text_never_becomes_a_fact(self, respond):
        self.say("I'm having a hard time.")
        respond.assert_not_called()
        self.say("local on")
        self.say("My name is Pat")
        self.say(RUN[0])
        self.say(RUN[1])
        self.say("How are speed and density related?")
        respond.assert_not_called()
        self.assertIn("Local", self.say("Can we talk about how time changes us?"))
        self.assertIn("unverified", self.say("local on"))
        self.assertNotIn("999", self.say("What do you know about me?"))
        self.say("reset")
        self.say("What makes a good weekend?")
        self.assertEqual(respond.call_args.args[1:], ([], ""))
        self.say("local off")
        self.say("Talk about birds.")
        self.assertEqual(respond.call_count, 2)

    def test_restate_last_accepted_factor_with_matching_subject(self):
        self.say("If speed doubles and mass stays fixed what happens to kinetic energy?")
        self.say("Sorry, I meant triple the speed. Same mass.")
        self.assertIn("9 times", self.say("How many times the original energy is that?"))
        self.assertIn("9", self.say("Why?"))
        self.assertNotIn("9 times", self.say("How many times the original density is that?"))
        self.say("reset")
        self.assertNotIn("9 times", self.say("What was the last multiplier?"))

    @patch("local_dialogue.respond")
    def test_self_knowledge_does_not_require_generated_prose(self, model):
        self.say("local on")
        self.assertIn("Hi", self.say("Hello there!"))
        self.assertIn("software", self.say("So, where did you grow up?"))
        self.assertIn("can't see", self.say("Can you see my desk?"))
        self.assertIn("session", self.say("Will you remember this tomorrow?"))
        self.assertIn("reset", self.say("How long do you remember my name?"))
        model.assert_not_called()

    def test_personal_recall_after_four_distractors(self):
        self.say("Hi, my name's Lena.")
        self.say("Oops, I mistyped that. It's Lina.")
        self.say("I'm a baker.")
        for message in ("What is density?", "How are speed and density related?", "Thanks", "Hello"):
            self.say(message)
        self.assertIn("Lina", self.say("What is my name?"))
        self.assertIn("baker", self.say("So what have you learned about me?"))
        self.say("reset")
        self.assertNotIn("baker", self.say("What have you learned about me?"))
        self.assertNotIn("Lina", self.say("What is my name?"))

    def test_no_install_both_public_commands(self):
        outputs = []
        for entry in ("chat.py", "experiments/scale_chat.py"):
            run = subprocess.run([sys.executable, "-B", "-X", "utf8", "-S", entry, "--compare", *RUN],
                                 cwd=ROOT, capture_output=True, check=True, encoding="utf-8", timeout=20)
            outputs.append(run.stdout)
            self.assertIn("Tiny unavailable", run.stdout)
            self.assertNotIn("Training", run.stdout)
            self.assertIn("60 miles", run.stdout.splitlines()[-1])
        self.assertEqual(*outputs)
