"""Offline controls. No installed Ollama model needed."""
import http.client
import json
from unittest import TestCase
from unittest.mock import patch

from experiments import local_dialogue as dialogue
from experiments import local_server


class LocalConversationTests(TestCase):
    def setUp(self):
        connect = patch.object(local_server.http.client, "HTTPConnection")
        self.http = connect.start()
        found = patch.object(local_server, "find", return_value=local_server.Server("Ollama", 11434, local_server.OLLAMA))
        found.start()
        self.addCleanup(found.stop)
        self.addCleanup(connect.stop)
        self.conn = self.http.return_value
        self.reply = self.conn.getresponse.return_value
        self.reply.status = 200
        self.answer = "I think the quiet might be part of the appeal."
        self.msg = {"role": "assistant", "content": self.answer}
        self.prepare()

    def prepare(self, **overrides):
        data = {"model": dialogue.MODEL, "done": True, "done_reason": "stop", "message": self.msg}
        self.reply.read.return_value = json.dumps({**data, **overrides}).encode()

    def ask(self, history=None, context=""):
        return dialogue.respond("I like to be outside.", [] if history is None else history, context)

    def payload(self):
        method, path, body, _ = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        return json.loads(body)

    def test_grounding_recent_complete_pairs_and_plain_reply(self):
        history = [(f"topic {i}", f"reply {i}") for i in range(6)]
        before = history.copy()
        facts = "Sam said they can run 20 miles a day."
        self.assertEqual(self.ask(history, facts), self.answer)
        self.assertEqual(history, before)
        self.http.assert_called_once_with("127.0.0.1", 11434, timeout=6)
        self.reply.read.assert_called_once_with(dialogue._LIMIT + 1)
        self.conn.close.assert_called_once()
        payload = self.payload()
        self.assertEqual(payload["model"], "qwen3:4b-instruct")
        self.assertNotIn("tools", payload)
        self.assertFalse(payload["stream"])
        messages = payload["messages"]
        self.assertEqual([m["role"] for m in messages], ["system"] + ["user", "assistant"]*4 + ["user"])
        self.assertEqual([m["content"] for m in messages[1:-1]], [s for p in history[-4:] for s in p])
        self.assertEqual(json.loads(messages[-1]["content"]),
                         {"current_turn": "I like to be outside.", "verified_session_facts": facts})
        self.assertNotIn(facts, messages[0]["content"])

    def test_without_facts_the_last_message_matches_the_history_format(self):
        turns = [("Pick a place.", "I'd go to the coast.")]
        self.ask(turns)
        self.assertEqual(self.payload()["messages"][1:], [
            {"role": "user", "content": turns[0][0]},
            {"role": "assistant", "content": turns[0][1]},
            {"role": "user", "content": "I like to be outside."},
        ])

    def test_history_never_crosses_calls_or_survives_a_dropped_correction(self):
        self.ask([("secret", "past"), ("é"*2500, "correction"), ("latest", "still here")])
        messages = self.payload()["messages"]
        self.assertEqual([m["content"] for m in messages[1:-1]], ["latest", "still here"])
        self.ask()
        self.assertEqual(len(self.payload()["messages"]), 2)

    def test_invalid_or_oversized_input_never_sends_a_fragment(self):
        for args in (("", [], ""), ("  ", [], ""), (42, [], ""), ("é"*2100, [], ""),
                     ("ok", [], "x"*4096), ("ok", [("half",)], ""), ("ok", [("", None)], "")):
            self.assertIsNone(dialogue.respond(*args))
        self.http.assert_not_called()

    def test_rejects_numbers_tool_calls_and_control_sequences(self):
        for content in ("", "  ", None, {}, "A"*801, "You ran 60 miles.", "Sixty miles.",
                        "Half a marathon.", "１２ km.", "I’ve calculated your total.",
                        "I saved your route.", "<think>private</think>", "x\x1b[0m", "\u202ehello"):
            self.prepare(message=dict(self.msg, content=content))
            self.assertIsNone(self.ask())
        for msg in ({"role": "user"}, {"tool_calls": [{"name": "do"}]}, {"thinking": "private"}):
            self.prepare(message={**self.msg, **msg})
            self.assertIsNone(self.ask())

    def test_rejects_single_quantity_and_action_claims_with_adverbs(self):
        for content in ("You ran one mile today.", "One.", "I've just saved your address.",
                        "We already checked your route.", "I have now calculated your pace."):
            with self.subTest(content):
                self.prepare(message=dict(self.msg, content=content))
                self.assertIsNone(self.ask())

        for content in ("That's one of the reasons.", "We can help one another."):
            with self.subTest(content):
                self.prepare(message=dict(self.msg, content=content))
                self.assertEqual(self.ask(), content)

    def test_generated_prose_cannot_make_common_firsthand_or_memory_claims(self):
        for content in ("I love hiking too!", "My childhood was fun.", "I grew up there.",
                        "I’ve tried that dish.", "I can see your desk.", "I’ll remember your address.",
                        "Sure. I'll call you Mo.", "I lived in Venice.", "My name is Morgan.",
                        "I like running in the rain.", "I can hear what you're saying."):
            with self.subTest(content):
                self.prepare(message=dict(self.msg, content=content))
                self.assertIsNone(self.ask())
        for content in ("I'd suggest a walk.", "I can't see your room.", "That sounds interesting.",
                        "My name is Corollary.", "I can see your point."):
            self.prepare(message=dict(self.msg, content=content))
            self.assertEqual(self.ask(), content)

    def test_outbound_commitments_are_not_drafts(self):
        for content in ("I'll reply to your friend’s message now.", "I’ve emailed them.",
                        "We can send your message.", "I'm going to text them.", "I just contacted her.",
                        "I'll reply to Sam now.", "I will respond to Alex.", "I emailed Sam.",
                        "I'm sending it now."):
            self.prepare(message=dict(self.msg, content=content))
            self.assertIsNone(self.ask())
        for content in ("I can help draft that.", 'Try “Sorry I went quiet. How are you?”'):
            self.prepare(message=dict(self.msg, content=content))
            self.assertEqual(self.ask(), content)

    def test_rephrase_only_a_complete_rejected_answer(self):
        with patch.object(dialogue, "request", side_effect=["I enjoy dancing.", "I'd dance."]) as ask:
            self.assertEqual(dialogue.respond("Imagine it", [], ""), "I'd dance.")
            self.assertEqual(ask.call_count, 2)
            self.assertNotIn("I enjoy dancing.", str(ask.call_args))
        with patch.object(dialogue, "request", return_value=None) as ask:
            self.assertIsNone(dialogue.respond("Imagine it", [], ""))
            ask.assert_called_once()

    def test_protocol_failures_never_echo_raw_response(self):
        for change in ({"done": 1}, {"done_reason": "length"}, {"model": "other"},
                       {"error": "private"}, {"message": "private"}):
            self.prepare(**change)
            self.assertIsNone(self.ask())
        for raw in (b'{"message":{}, "message":{}}', b"["*2000, b"\xff", b"!"*(dialogue._LIMIT + 1)):
            self.reply.read.return_value = raw
            self.assertIsNone(self.ask())

    def test_disconnect_redirect_timeout_and_no_retry(self):
        self.reply.status = 307
        self.assertIsNone(self.ask())
        self.reply.read.assert_not_called()
        for error in (TimeoutError(), ConnectionRefusedError(), http.client.BadStatusLine("private")):
            self.conn.getresponse.side_effect = error
            self.assertIsNone(self.ask())
        self.assertEqual(self.http.call_count, 4)
        self.assertEqual(self.conn.request.call_count, 4)
        self.assertEqual(self.conn.close.call_count, 4)
