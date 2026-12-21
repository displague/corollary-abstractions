"""Deterministic checks for session identity. The original misses are regressions."""

import unittest

from experiments.chat_identity import Identity


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.chat = Identity()

    def test_preferred_name_self_and_correction(self):
        chat = self.chat
        self.assertIn("Cam.", chat.reply("I'm Cameron. You can call me Cam."))
        self.assertEqual(chat.name, "Cam")
        self.assertIn("Cameron", chat.reply("Actually, let's go with Cameron."))
        self.assertEqual(chat.name, "Cameron")
        self.assertIn("Corollary", chat.reply("And what should I call you?"))
        self.assertIn("Cameron", chat.reply("Remind me what we decided to call me."))
        self.assertNotIn("Corollary", chat.summary())
        self.assertNotIn("Cam.", chat.summary())

    def test_name_never_crosses_session_boundary(self):
        self.assertIn("Jo", self.chat.reply("My name is Jo."))
        self.assertIn("Jo", self.chat.reply("Do you still know my name?"))
        fresh = Identity()
        self.assertEqual(fresh.summary(), "")
        self.assertNotIn("Jo", fresh.reply("What's my name?"))
        self.assertIsNone(fresh.reply("Do you still know my name or what speed I mentioned?"))

    def test_explicit_names_can_take_several_forms(self):
        for message, expected in (
            ("My name’s Renée.", "Renée"),
            ("I go by O'Neill.", "O'Neill"),
            ("Hi, my name is Jo Lee.", "Jo Lee"),
            ("Could you call me Anne-Marie?", "Anne-Marie"),
            ("Actually, call me max instead.", "max"),
            ("My name is Lin, but you can call me Li.", "Li"),
            ("I prefer to be called Noor", "Noor"),
        ):
            with self.subTest(message):
                self.assertIn(expected, self.chat.reply(message))
                self.assertEqual(self.chat.name, expected)

    def test_ambiguous_introduction_is_a_question(self):
        chat = self.chat
        self.assertIn("call you Morgan?", chat.reply("I'm Morgan."))
        self.assertEqual(chat.summary(), "")
        self.assertIn("Morgan", chat.reply("Yes."))
        self.assertEqual(chat.name, "Morgan")
        self.assertIn("call you Eli?", chat.reply("Actually, Eli."))
        self.assertIsNone(chat.reply("No"))
        self.assertEqual(chat.name, "Morgan")

    def test_expire_context_even_when_turn_is_unrecognized(self):
        chat = self.chat
        chat.reply("I'm Toni.")
        self.assertIsNone(chat.reply("Can we talk about books?"))
        self.assertIsNone(chat.reply("yes"))
        self.assertEqual(chat.name, "")
        chat.reply("Call me Jo.")
        self.assertIsNone(chat.reply("What about the area?"))
        self.assertIsNone(chat.reply("Actually, let's go with Sam."))
        self.assertEqual(chat.name, "Jo")

    def test_ordinary_statements_and_other_people_are_not_names(self):
        for message in (
            "I'm Happy", "I'm tired.",
            "I am Unknown.", "I'm Running.", "I'm a bit lost.", "I'm Sam?",
            "Her name is Chris.", "I didn't say call me Sue.", "Call me at 5.",
            "If my name is Leo, what would you call me?", "My name is Jo\x1b[0m",
            "My name is " + "A" * 80, "I like reading?", "Actually, make it five.",
        ):
            with self.subTest(message):
                chat = Identity()
                self.assertIsNone(chat.reply(message))
                self.assertEqual(chat.summary(), "")

    def test_typo_changes_the_record_and_spelling_after_distractors(self):
        # Development regression from the first published unseen case.
        chat = self.chat
        chat.reply("Hi, my name's Lena.")
        self.assertIn("Lina", chat.reply("Oops, I mistyped that. It's Lina."))
        self.assertIn("Lina", chat.reply("How do you spell my name?"))
        for turn in ("What's your name?", "I like climbing.", "Hi.", "I'm a runner."):
            chat.reply(turn)
        self.assertIn("Lina", chat.reply("Could you spell my name?"))
        self.assertIn("Lina", chat.summary())
        self.assertNotIn("Lena", chat.summary())
        self.assertNotIn("Lina", Identity().reply("How do you spell my name?"))

    def test_typo_requires_a_live_name_exchange(self):
        chat = self.chat
        chat.reply("Call me Mali.")
        self.assertIn("Malia", chat.reply("Sorry, I misspelled my name. It's Malia."))
        self.assertEqual(chat.name, "Malia")
        self.assertIsNone(chat.reply("Oops, I mistyped that. It's Malia?"))
        self.assertIsNone(chat.reply("I ran 10 miles yesterday."))
        self.assertIsNone(chat.reply("I mistyped that. It's Monday."))
        self.assertEqual(chat.name, "Malia")
        self.assertIsNone(Identity().reply("Oops, I mistyped that. It's Mira."))

    def test_courtesy_and_role_are_grounded_in_user_statements(self):
        # Development regression from the second published unseen case.
        chat = self.chat
        self.assertIn("Corollary", chat.reply("Hey, what should I call you?"))
        self.assertIn("don't know", chat.reply("Do you know what I do for a living?"))
        self.assertIn("baker", chat.reply("I'm a baker."))
        self.assertIn("I'm a baker", chat.summary())
        self.assertIn("You said", chat.summary())
        self.assertEqual(chat.name, "")
        self.assertIn("I'm a baker", chat.reply("What do I do for a living?"))
        self.assertIn("Corollary", chat.reply("Hello, what can I call you?"))

    def test_descriptions_do_not_imply_employment(self):
        chat = self.chat
        chat.reply("Call me Bo.")
        for description in ("I'm a runner", "I'm an engineer", "I am a long-distance swimmer"):
            with self.subTest(description):
                self.assertIn(description, chat.reply(description))
                self.assertIn(description, chat.summary())
                self.assertIn("don't know", chat.reply("What's my job?"))
                self.assertEqual(chat.name, "Bo")
        self.assertIn("I work as a violin maker", chat.reply("I work as a violin maker."))
        chat.reply("I'm an amateur cyclist.")
        self.assertIn("I work as a violin maker", chat.reply("What's my occupation?"))
        self.assertIn("amateur cyclist", chat.summary())
        self.assertIn("violin maker", chat.summary())
        self.assertEqual(chat.name, "Bo")
        chat.reply("Forget my job.")
        self.assertTrue(chat.forgetting)
        self.assertNotIn("violin maker", chat.summary())
        self.assertIn("don't know", chat.reply("What do I do for work?"))
        self.assertEqual(chat.name, "Bo")

    def test_no_role_from_rates_moods_questions_or_unrelated_claims(self):
        chat = self.chat
        chat.reply("I'm a sailor.")
        previous = chat.summary()
        for turn in (
            "I'm a little tired.", "I am a bit worried.", "I'm an hour late.",
            "I'm a distance runner that can run 20 miles per day.", "I am a mile away.",
            "I'm a runner at 6 mph.", "I'm a runner who jogs.", "I'm a runner and swimmer.",
            "I'm a pilot?", "I'm not a pilot.", "If I were a pilot, would that matter?",
            "They are a pilot.", "I might be an engineer.", "I'm a fan of films.",
            "I am a cyclist. I like trains.", "I work as a " + "x" * 150,
        ):
            with self.subTest(turn):
                self.assertIsNone(chat.reply(turn))
                self.assertEqual(chat.summary(), previous)

    def test_negations_alternatives_and_phone_calls_cannot_change_identity(self):
        for message in (
            "Could you call me tomorrow?", "Please call me back.", "My name is not Drew.",
            "Call me if you’re free.", "Call me Ada or Alice.", "I prefer not to answer.",
            "Actually, I prefer not to say.", "My name is a secret.", "Call me after lunch.",
            "I go by bike.", "I go by train.", "I go by bus.", "I go by car.", "It's Friday.",
        ):
            with self.subTest(message):
                chat = Identity()
                chat.reply("I like reading.")
                chat.reply("Call me Dee.")
                before = chat.summary()
                self.assertIsNone(chat.reply(message))
                self.assertEqual(chat.summary(), before)

    def test_preferences_have_their_own_correction_scope(self):
        chat = self.chat
        chat.reply("My name is Sol.")
        self.assertIn("reading", chat.reply("I like reading."))
        chat.reply("I enjoy walking in the park.")
        self.assertIn("cycling", chat.reply("Actually, I prefer cycling instead."))
        likes = chat.reply("What do I like?")
        self.assertIn("reading", likes)
        self.assertIn("cycling", likes)
        self.assertNotIn("walking", likes)
        self.assertNotIn("instead", likes)
        self.assertEqual(chat.name, "Sol")
        self.assertIn("Sol", chat.reply("What should you call me?"))

    def test_comparison_preserves_the_preferred_option(self):
        self.chat.reply("I prefer coffee to tea.")
        self.assertEqual(self.chat.summary(), "You prefer coffee to tea.")
        self.assertEqual(self.chat.reply("What are my preferences?"), self.chat.summary())

    def test_selective_forgetting_is_a_one_turn_signal(self):
        chat = self.chat
        chat.reply("Call me Ash.")
        chat.reply("I love pottery.")
        self.assertFalse(chat.forgetting)
        chat.reply("Please forget my name.")
        self.assertTrue(chat.forgetting)
        self.assertNotIn("Ash", chat.summary())
        self.assertIn("pottery", chat.summary())
        chat.reply("My name is Pat.")
        self.assertFalse(chat.forgetting)
        chat.reply("Forget my preferences")
        self.assertTrue(chat.forgetting)
        self.assertNotIn("pottery", chat.summary())
        self.assertEqual(chat.name, "Pat")
        self.assertIsNone(chat.reply("What is the area?"))
        self.assertFalse(chat.forgetting)
