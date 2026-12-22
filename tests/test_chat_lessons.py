"""Exercise the same offline readers through chat.py's normal registration path."""

from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from io import StringIO
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(ROOT))
from dialogue import Chat
from reader_registry import Registry
from scale_chat import main

RESULTS = ROOT/"results"
REPORT = RESULTS/"lesson_trial.json"


class Isolation(unittest.TestCase):
    def test_opt_in_does_not_change_old_modes(self):
        for chat in (Chat(), Chat(concepts=True)):
            self.assertFalse(chat.lessons)
            self.assertIsNone(chat.owner_binding)
            self.assertIsNone(chat.vocabulary_binding)

    def test_fail_closed_when_dependencies_are_missing(self):
        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            Chat(lessons=True, registry=Registry())

    def test_incompatible_options(self):
        for flag in ("--local", "--assist", "--legacy"):
            output = StringIO()
            with patch.object(sys, "argv", ["chat.py", "--lessons", flag]), \
                    redirect_stderr(output), self.assertRaises(SystemExit) as error:
                main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn("conversational reader" if flag == "--legacy" else "run offline", output.getvalue())


@unittest.skipUnless(find_spec("torch") and REPORT.exists() and all(
    (RESULTS/f).is_file() for f in json.loads(REPORT.read_bytes())["hashes"]),
    "requires offline lesson and concept checkpoints")
class LessonChat(unittest.TestCase):
    def setUp(self):
        import torch
        self.addCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        for endpoint in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))

    def test_cli_explanations_and_reset(self):
        report = "Zara brels Milo's glippet might hold 8 eggs."
        turns = ["Milo's glippet holds 5 eggs.", "Brels means thinks.", report, "Why?",
                 "How many eggs can Milo's glippet hold?", "reset", "Brels means says.", report,
                 "Why?", "local on"]
        output = StringIO()
        with patch.object(sys, "argv", ["chat.py", "--lessons", *turns]), redirect_stdout(output):
            main()
        text = output.getvalue()
        for fragment in ("Zara thinks the limit", "Zara said the limit", "glippet is 5 eggs.",
                         "You taught me “Brels means thinks.”", "You taught me “Brels means says.”",
                         "session stays offline"):
            self.assertIn(fragment, text)
        self.assertEqual(text.count(f'I used “{report}”'), 2)

    def test_default_registrations_reproduce_the_first_conversations(self):
        from lesson_trial import entries, events, lessons, run_turn, teach
        trial = json.loads(REPORT.read_bytes())
        chat = Chat(lessons=True)
        self.assertIn("Offline experiment", chat.welcome())
        self.assertIn("Offline word lessons", chat.reply("help"))
        def offline(record):
            # The explicitly offline command omits the older suggestion to try local generation.
            hint = " For open conversation, type 'local on' if you have Ollama running."
            return dict(record, reply=record["reply"].removesuffix(hint))
        for name, cases in json.loads((RESULTS/"lesson_cases.json").read_bytes()).items():
            for j, c in enumerate(cases):
                for world in (0, 1):
                    chat.reply("reset")
                    self.assertFalse(entries(chat))
                    retained = trial["scores"]["learned"][name]["rows"][j][world]
                    schedule = lessons(c, world)[::(-1 if (world+j) % 2 else 1)]
                    for e, expected in zip(schedule, retained["training"], strict=True):
                        self.assertEqual(teach(chat, chat.vocabulary_binding.load(), e.evidence, e), offline(expected))
                    for (f, _, _), record in zip(events(c, world), retained["turns"], strict=True):
                        row = run_turn(chat, chat.owner_binding.load(), f)
                        self.assertEqual(row, offline({k: record[k] for k in row}))

    def test_prior_glippet_example_survives_opt_in(self):
        from owner_trial import contents
        for mode in (False, True):
            chat = Chat(concepts=True, lessons=mode, compare=True)
            chat.reply("A glippet is a container that holds twelve marbles.")
            chat.reply("A glippet becomes a florp when it's completely full.")
            chat.reply("The third of my glippets has 8 marbles, the first has 12 and the second has 9.")
            before = contents(chat)
            self.assertIn("1 of 3", chat.reply("How many florps do I have?"))
            self.assertIn("room for 7 more", chat.reply("How much space is left?"))
            self.assertIn("29", chat.reply("Why?"))
            self.assertEqual(contents(chat), before)
            if mode:
                words = chat.concepts.instances.words
                for label in ("florp", "florps"):
                    chat.reply(f"{label} means says.")
                    self.assertNotIn(label, words.entries)
                self.assertEqual(contents(chat), before)

    def test_a_taught_verb_cannot_also_be_a_new_plural_label(self):
        from owner_trial import contents
        chat = Chat(lessons=True)
        chat.reply("Florps means thinks.")
        chat.reply("A glippet is a container that holds twelve marbles.")
        before = contents(chat)
        self.assertIn("different name", chat.reply("A glippet becomes a florp when it's completely full."))
        self.assertIn("Florps means thinks.", chat.reply("Why?"))
        self.assertEqual(contents(chat), before)
        self.assertEqual(set(chat.concepts.instances.words.entries), {"florps"})
