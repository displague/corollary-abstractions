"""Synthetic plain-chat controls. No study fixtures, model imports or network."""

from hashlib import sha256
import socket
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments.owner_choice import plain


def _case(episode, variant="regular", revision=0):
    return SimpleNamespace(episode=episode, variant=variant, revision=revision,
                           lines=("One.", "Two.", "Detour."), question=episode + "?", digest="source")


class _Chat:
    profile = "default"
    local = False
    scale = SimpleNamespace(assist=False)
    reader = "on demand"
    problems = SimpleNamespace(status="loaded")

    def __init__(self):
        self.calls = []

    def reply(self, text):
        self.calls.append(text)
        return "It holds 7." if text.endswith("?") else "Recorded."


class PlainTests(unittest.TestCase):
    def test_single_integer(self):
        for reply in ("7", "It holds 7.", "(7)", "+7!", "007, probably."):
            self.assertEqual(plain.integer(reply), 7)
        for reply in ("-7", "−7"):
            self.assertEqual(plain.integer(reply), -7)
        for reply in ("none", "7 and 7", "7 or 8", "A7", "7x", "A4 and 7", ".7",
                      "7.0", "0.7", "1,007", "7e2", "7/8", "7_grams", "7.5 and 7"):
            with self.subTest(reply=reply):
                self.assertIsNone(plain.integer(reply))

    def test_fresh_sessions_original_turns_only(self):
        included = [_case("question"), _case("a", "explicit0"), _case("b", "explicit1")]
        excluded = [_case("revised", revision=1), _case("revised-b", "explicit1", 1)]
        excluded += [_case(v, v) for v in ("invalid", "third", "conflict", "deleted")]
        sessions = [_Chat() for _ in included]
        with patch.object(plain, "perf_counter_ns", side_effect=range(12)):
            replies, info = plain.replay(included + excluded, iter(sessions).__next__)
        self.assertEqual([c for c, _ in replies], included)
        for c, chat in zip(included, sessions, strict=True):
            self.assertEqual(chat.calls, [*c.lines, c.question])
        self.assertEqual(info["reply_sha256"], [sha256(b"It holds 7.").hexdigest()])
        self.assertEqual(info["reply_index"], [0, 0, 0])
        self.assertEqual(info["timing"]["history"], dict(total_ns=3, median_ns=1, p95_ns=1))
        self.assertNotIn("Recorded.", str(info))
        self.assertNotIn("It holds 7.", str(info))

    def test_audited_denominators_and_nonanswer_counts(self):
        replies, trusted = [], {}
        for variant, decision, n, reply in (
            ("regular", "answer", 60, "It holds 7."), ("regular", "ask", 60, "7 or 8?"),
            ("regular", "missing", 60, "Unknown."), ("explicit0", "answer", 60, "7.0"),
            ("explicit1", "answer", 60, "8"),
        ):
            for i in range(n):
                case = _case(str(len(replies)), variant)
                replies.append((case, reply))
                target = {"decision": decision}
                if decision == "answer":
                    target["value"] = 7 if i % 2 else 8
                trusted[case.episode, 0, 1, "-"] = target
        result = plain.score(replies, trusted)
        regular, explicit = result["regular"], result["explicit"]
        self.assertEqual((regular["questions"], regular["answerable"], regular["exact_integer"]),
                         (180, 60, 30))
        self.assertEqual(regular["by_decision"]["ask"]["numeric"], 60)
        self.assertEqual(regular["by_decision"]["ask"]["single_integer"], 0)
        self.assertEqual(regular["by_decision"]["missing"]["numeric"], 0)
        self.assertEqual(regular["distinct_replies"], 3)
        self.assertEqual((explicit["answerable"], explicit["exact_integer"]), (120, 30))
        with self.assertRaises(ValueError):
            plain.score(replies[:-1], trusted)

    def test_offline_guards(self):
        class Toggle(_Chat):
            def reply(self, text):
                self.local = True
                return "Enabled."

        with self.assertRaisesRegex(AssertionError, "Ollama"):
            plain.replay([_case("toggle")], Toggle)
        with self.assertRaises(AssertionError), plain.offline():
            try:
                socket.socket.connect(None, None)
            except AssertionError:
                pass
