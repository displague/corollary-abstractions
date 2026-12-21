"""Controls for learned roles, observed channels and read-only dialogue."""

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))

from dialogue import Chat
from reference_chat import utterances
from reference_stories import stories

TORCH = importlib.util.find_spec("torch") is not None


class InputTests(unittest.TestCase):
    def test_balanced_turns_and_switched_speakers(self):
        a, b = list(stories(500)), list(stories(500, varied=True))
        self.assertEqual(len(a), len(b))
        seen = set()
        for row, variant in zip(a, b):
            self.assertEqual((row.index, row.scopes, row.actors, row.speaker),
                             (variant.index, variant.scopes, variant.actors, variant.speaker))
            for i, (author, _) in enumerate(row.history):
                self.assertEqual(author, ("user", "assistant")[i % 2])
            if row.speaker in (0, 1):
                self.assertEqual(row.index % 2, row.speaker)
                self.assertEqual(row.requested, 3)
                seen.add(row.speaker)
        self.assertEqual(seen, {0, 1})

    def test_no_models_no_service_no_cross_session_history(self):
        with tempfile.TemporaryDirectory() as directory, patch("local_dialogue.request") as net:
            chat = Chat(compare=True, weights=Path(directory) / "absent.pt")
            chat.reply("A gray canoe.")
            chat.reply("A new topic.")
            self.assertIsNone(chat.references.last)
            self.assertEqual(chat.references.status, "no checkpoints")
            chat.reply("reset")
            self.assertEqual(utterances(chat.recent), [])
            net.assert_not_called()

    def test_only_unmatched_offline_comparisons_request_a_reference(self):
        chat = Chat(weights=Path("missing.pt"))
        with patch.object(chat.references, "consider") as guess, patch("local_dialogue.request"):
            chat.reply("Anything interesting?")
            chat.reply("compare")
            chat.reply("What is density?")
            chat.reply("local on")
            chat.reply("Anything interesting?")
            guess.assert_not_called()

    def test_bounded_pairs_keep_exact_speaker(self):
        pairs = [(str(i), "answer"+str(i)) for i in range(7)]
        turns = utterances(pairs)
        self.assertEqual(len(turns), 8)
        self.assertEqual(turns[:2], [("user", "3"), ("assistant", "answer3")])


@unittest.skipUnless(TORCH, "requires PyTorch")
class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import reference_reader as rr
        import reference_trial as trial
        import torch
        cls.rr, cls.trial, cls.torch = rr, trial, torch

    def test_unseen_names_match_before_embedding(self):
        rr = self.rr
        source = [("user", "Wug"), ("assistant", "Zeb")]
        a = rr.encode(source, "Wug", {})
        b = rr.encode(source, "Zeb", {})
        self.assertEqual(a[0], b[0])
        self.assertNotEqual(a[2], b[2])
        self.assertEqual(a[2][1][0], b[2][2][0])
        self.assertEqual(rr.encode(source, "Wug", {}, hide_channel=True)[1], [0]*9)

    def test_channel_changes_absolute_perspective_only(self):
        rr, t = self.rr, self.torch
        model = rr.Reader({}).eval()
        inputs = rr.tensorize([rr.encode([(who, "Wug")], "Query", {}) for who in rr.SUBJECTS[:2]])
        with t.inference_mode():
            _, absolute, mood, relative, *_ = model(*inputs)
        t.testing.assert_close(relative[0], relative[1])
        t.testing.assert_close(mood[0], mood[1])
        t.testing.assert_close(absolute[0, 0], absolute[1, 0, [1, 0, 2]])

    def test_agreement_requires_source_person_scope_and_score(self):
        rr = self.rr
        good = (0, [0], [1], .95)
        self.assertEqual(rr.agree([good]*3), rr.Reading(0, "user", "hypothetical"))
        for bad in ((-1, [0], [1], .95), (0, [1], [1], .95), (0, [0], [0], .95),
                    (0, [0], [1], .69)):
            self.assertIsNone(rr.agree([good, bad, good]))
        self.assertIsNone(rr.agree([good]))

    def test_wrong_owner_and_false_alarms_cost_complete_credit(self):
        rr = self.rr
        row = dict(history=[["assistant", "text"]], query="Q", index=0, subject="user", scope="reported")
        alternate = dict(row, subject="assistant")
        label = rr.Reading(0, "assistant", "reported")
        score = self.trial.metrics([row, alternate], [label, label], paired=True)
        self.assertEqual((score["address"], score["exact"], score["both"]), (2, 1, 0))
        negative = dict(row, index=-1, subject=None, scope=None)
        self.assertEqual(self.trial.metrics([negative], [label])["false_alarm"], 1)
        with self.assertRaises(ValueError):
            self.trial.metrics([row, row], [label, label], paired=True)
        with self.assertRaises(ValueError):
            self.trial.run({"a": [], "b": [], "c": []})

    def test_hypothesis_stays_out_of_memory_and_cannot_recur(self):
        chat = Chat(compare=True, weights=Path("missing.pt"))
        chat.reply("Imagine you have the velvet rug.")
        chat.reply("What is density?")
        before = chat._memory()
        chat.references.models = [object()]
        chat.references.status = "loaded"
        with patch("reference_reader.propose", return_value=self.rr.Reading(0, "assistant", "hypothetical")):
            text = chat.reply("Who has the velvet rug?")
            self.assertIn("You said", text)
            self.assertIn("hypothetical", text)
            self.assertIn("concerned me", text)
        self.assertEqual(chat._memory(), before)
        self.assertEqual(chat.recent[-1][1], "")
        self.assertIn("Three tiny readers", chat.reply("Why?"))
        self.assertIsNone(chat.references.last)
        chat.reply("forget my name")
        self.assertNotIn("velvet", str(chat.recent))

    def test_overlong_or_empty_quotes_are_suppressed(self):
        chat = Chat(compare=True, weights=Path("missing.pt"))
        ref = chat.references
        ref.models, ref.status = [object()], "loaded"
        with patch("reference_reader.propose", return_value=self.rr.Reading(0, "user", "reported")):
            for source, query in [("", "Q"), ("x "*41, "Q"), ("X", "q "*41)]:
                self.assertIsNone(ref.consider([(source, "")], query))
            self.assertIsNotNone(ref.consider([("x "*40, "")], "Q"))
