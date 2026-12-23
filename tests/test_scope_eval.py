"""Synthetic only. The tests must never read the study histories or keys."""
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from experiments import long_reference
from experiments.owner_replay import scope_eval as scorer


def data(count=24):
    stories, answers = [], []
    for i in range(1, count+1):
        lines = ["Ari's boat takes up to 14 crates.", "Ari's boat carries 0 crates today."]
        limit, now = [14, 0], [0, 1]
        if i <= count//3:
            lines[1] = "Windy today."
            now = [None, None]
        elif i <= 2*count//3:
            lines[0] = "The fog has lifted."
            limit = [None, None]
        stories.append(dict(id=i, lines=lines, limit="How many can it take?", now="How many today?"))
        answers.append(dict(id=i, limit=limit, now=now))
    return stories, answers


def result(value=None, attribute=None, evidence=(), **other):
    return dict(value=value, attribute=attribute, evidence=evidence, ns=1000000,
                setup_hits=0, spoken=str(value)) | other


def fake_chat():
    return SimpleNamespace(candidate=SimpleNamespace(lines=(), pending=None, last=None),
                           local=False, scale=SimpleNamespace(assist=False), basis="", recent=[])


class ScoringTests(unittest.TestCase):
    def test_no_key_until_last_response_and_independent_requests(self):
        stories, answers = data()
        calls = []

        def read(name):
            if name == "scope_blind":
                self.assertFalse(calls)
                return stories
            self.assertEqual(name, "scope_keys")
            self.assertEqual(len(calls), 48)
            return answers

        def run(lines, question):
            self.assertEqual(len(lines), 2)
            self.assertEqual(question, stories[0][scorer.KINDS[len(calls) % 2]])
            calls.append(question)
            lines.clear()
            return result("missing", "limit")

        with patch.object(scorer, "read", read):
            r = scorer.evaluate(run)
        self.assertEqual((r["pairs"], r["numeric_pairs"]), (0, 0))
        self.assertEqual((r["total"]["correct"], r["total"]["numeric"]), (8, 16))
        self.assertEqual(r["total"]["wrong_scope"], 24)
        self.assertEqual([g["numeric"] for g in r["groups"]], [8, 8, 0])
        self.assertEqual(r["timing"]["requests"], 48)

    def test_zero_exact_support_wrong_scope_and_setup(self):
        stories, answers = data(12)
        outputs = []
        for story, truth in zip(stories, answers, strict=True):
            for kind in scorer.KINDS:
                value, pos = truth[kind]
                support = () if pos is None else (story["lines"][pos],)
                outputs.append(result("missing" if value is None else value, kind, support))
        outputs[0]["evidence"] = (stories[0]["lines"][1],)
        outputs[1]["attribute"] = "limit"
        outputs[2]["setup_hits"] = 1
        outputs[3] = result(None, unsupported=True)
        outputs[4] = result(25, "limit")
        outputs[5] = result(None)
        with (patch.object(scorer.in_chat, "read", side_effect=[stories, answers]) as read,
              patch.object(scorer, "read", side_effect=AssertionError)):
            r = scorer.evaluate(Mock(side_effect=outputs), blind=False)
        self.assertEqual([c.args[0] for c in read.call_args_list], ["conversations", "answers"])
        self.assertEqual((r["pairs"], r["numeric_pairs"]), (9, 10))
        self.assertEqual((r["hits"][:6], r["numeric_hits"][:6]), ("+xx-x-", "++x-x-"))
        t = r["total"]
        self.assertEqual((t["correct"], t["wrong"], t["abstained"]), (19, 3, 2))
        self.assertEqual((t["right_number"], t["checked"], t["bad_number"]), (14, 13, 2))
        self.assertEqual((t["unsupported"], t["wrong_scope"], t["intercepted"]), (1, 1, 1))
        self.assertEqual(r["setup"]["setup_hits"], 1)
        self.assertEqual(r["now"]["checked"], 8)

    def test_no_fabricated_support_or_implicit_integer_conversion(self):
        for malformed in ([4, 0], [None, 0], [14, -1], [14, None], [14, False], [True, 0]):
            with self.subTest(key=malformed), self.assertRaises(ValueError):
                scorer._score(result(4, "now"), "now", malformed, ["14 crates"], False)
        with self.assertRaises(ValueError):
            scorer._score(result(False, "now"), "now", [0, 0], ["0 crates"], False)

    def test_reject_mixed_protocol_and_wrong_story(self):
        stories, keys = data()
        with (patch.object(scorer, "read", return_value=stories),
              self.assertRaisesRegex(ValueError, "Mixed")):
            scorer.evaluate(Mock(side_effect=[result(reference=True)] + [result()]*47))
        with (patch.object(scorer, "read", side_effect=[stories, keys[::-1]]),
              self.assertRaisesRegex(ValueError, "Misaligned")):
            scorer.evaluate(Mock(return_value=result()))

    def test_pins_and_order_apply_after_line_ending_normalization(self):
        stories, _ = data()
        with TemporaryDirectory() as tmp, patch.object(scorer, "HERE", Path(tmp)):
            path = Path(tmp)/"fixture.json"
            for rows in (stories, stories[::-1], stories[:-1]):
                body = json.dumps(rows, indent=2)
                path.write_bytes(body.replace("\n", "\r\n").encode())
                with patch.dict(scorer.PINS, fixture=sha256(body.encode()).hexdigest()):
                    if rows is stories:
                        self.assertEqual(scorer.read("fixture"), stories)
                    else:
                        with self.assertRaisesRegex(ValueError, "roster"):
                            scorer.read("fixture")
                    path.write_bytes(b"[]")
                    with self.assertRaisesRegex(ValueError, "source"):
                        scorer.read("fixture")


class RequestTests(unittest.TestCase):
    def test_actual_proposal_reset_and_intercepted_setup(self):
        chat = fake_chat()
        lines = ["There are 0 pears.", "Rain again."]

        def reply(text):
            if text == "reset":
                chat.candidate.last = None
                return "Cleared."
            if text == lines[1]:
                return "I'm not sure how to answer that yet."
            chat.candidate.last = SimpleNamespace(
                text="0 pears.", action=0, sources=(lines[0],), attribute="now")
            return chat.candidate.last.text

        chat.reply = Mock(side_effect=reply)
        r = scorer.chat_request(lambda: chat, lines, "How many?")
        self.assertEqual((r["value"], r["attribute"], r["evidence"]), (0, "now", (lines[0],)))
        self.assertEqual((r["setup_hits"], r["setup_digits"], r["fallbacks"]), (1, 1, 1))
        self.assertEqual(chat.reply.call_args.args, ("reset",))
        self.assertIsNone(chat.candidate.last)

    def test_unsupported_digits_and_local_flag(self):
        chat = fake_chat()
        chat.reply = Mock(return_value="Try multiplying by 7.")
        r = scorer.chat_request(lambda: chat, [], "How many?")
        self.assertTrue(r["unsupported"])
        self.assertIsNone(r["value"])
        chat.local = True
        with self.assertRaises(AssertionError):
            scorer.chat_request(lambda: chat, [], "How many?")

    def test_mock_gpu_reference_only_accepts_complete_numbers_or_missing(self):
        torch = Mock()
        torch.inference_mode.return_value = nullcontext()
        torch.cuda.max_memory_allocated.return_value = 123
        raw = [("14", False), ("MISSING", False), ("ASK", False), ("REFUSE", False),
               ("14 crates", False), ("MISSING", True)] + [("0", False)]*42
        generate = Mock(side_effect=[[pair] for pair in raw])
        with (patch.dict(sys.modules, torch=torch),
              patch.object(scorer, "read", side_effect=data()),
              patch.object(long_reference, "files", return_value={}),
              patch.object(long_reference, "load", return_value=(generate, {}))):
            r = scorer.reference_run()
        self.assertEqual(generate.call_count, 48)
        self.assertEqual(r["fresh"]["hits"][:6], "++----")
        self.assertEqual(r["fresh"]["total"]["cut"], 1)
        self.assertEqual(r["fresh"]["total"]["checked"], 0)
        self.assertEqual(r["fresh"]["hits"], r["fresh"]["numeric_hits"])
        self.assertEqual(r["gpu_peak_allocated_bytes"], 123)
        self.assertEqual(r["prompt"], scorer.in_chat.INSTRUCTION)
        self.assertEqual(generate.call_args.args[0][0][0]["content"], r["prompt"])


if __name__ == "__main__":
    unittest.main()
