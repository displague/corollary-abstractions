"""Which local server is used, and how its reply is checked. No server needed."""
import http.client
import json
import os
from unittest import TestCase
from unittest.mock import patch

from experiments import local_dialogue as dialogue
from experiments import local_server as local

UNSLOTH = {"data": [{"id": "small-chat"}]}
IDLE = {"data": [{"id": "big", "type": "llm", "state": "not-loaded"},
                 {"id": "text-embed-x", "type": "embeddings", "state": "loaded"}]}
READY = {"data": [*IDLE["data"], {"id": "mid", "type": "vlm", "state": "loaded"}]}
TAGS = {"models": [{"name": local.OLLAMA}]}


class LocalServerTests(TestCase):
    def setUp(self):
        for patcher in (patch.object(local, "_get", side_effect=lambda port, path: self.up.get(port)),
                        patch.dict(os.environ)):
            patcher.start()
            self.addCleanup(patcher.stop)
        os.environ.pop("COROLLARY_LOCAL_MODEL", None)
        os.environ.pop("COROLLARY_LOCAL_KEY", None)
        connect = patch.object(local.http.client, "HTTPConnection")
        self.http = connect.start()
        self.addCleanup(connect.stop)
        self.conn = self.http.return_value
        self.answer = self.conn.getresponse.return_value
        self.answer.status = 200
        local.forget()
        self.addCleanup(local.forget)

    def look(self, **up):
        self.up = {int(k[1:]): v for k, v in up.items()}
        local.forget()
        return local.find()

    def test_unsloth_then_lm_studio_then_ollama(self):
        self.assertEqual(self.look(p8888=UNSLOTH, p1234=READY, p11434=TAGS).name, "Unsloth")
        self.assertEqual(self.look(p1234=READY, p11434=TAGS), local.Server("LM Studio", 1234, "mid"))
        self.assertEqual(self.look(p11434=TAGS).name, "Ollama")
        self.assertIsNone(self.look())
        self.assertIn("can't find", local.missing())

    def test_an_unloaded_model_is_never_forced_to_load(self):
        self.assertEqual(self.look(p1234=IDLE, p11434=TAGS).name, "Ollama")
        self.assertIsNone(self.look(p1234=IDLE).model)
        self.assertIn("LM Studio is running with no model", local.missing())
        self.assertIsNone(dialogue.respond("Hello there.", [], ""))
        self.http.assert_not_called()
        os.environ["COROLLARY_LOCAL_MODEL"] = "big"
        self.assertEqual(self.look(p1234=IDLE).model, "big")

    def reply(self, content="Rest up.", **choice):
        message = {"role": "assistant", "content": content, "reasoning_content": "", "tool_calls": []}
        self.answer.read.return_value = json.dumps({"model": "mid", "choices": [
            {"finish_reason": "stop", "message": message, **choice}]}).encode()
        return dialogue.respond("My back hurts.", [], "")

    def test_standard_request_and_checked_reply(self):
        os.environ["COROLLARY_LOCAL_KEY"] = "k"
        self.look(p1234=READY)
        self.assertEqual(self.reply(), "Rest up.")
        self.http.assert_called_once_with("127.0.0.1", 1234, timeout=6)
        method, path, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, path, headers["Authorization"]), ("POST", "/v1/chat/completions", "Bearer k"))
        sent = json.loads(body)
        self.assertEqual((sent["model"], sent["max_tokens"], sent["seed"]), ("mid", 128, 11))
        self.assertIsNone(self.reply(finish_reason="length"))
        self.assertIsNone(self.reply("You ran 60 miles."))
        self.assertIsNone(self.reply(message={"role": "assistant", "content": "ok", "tool_calls": [{}]}))
        self.answer.read.return_value = b'{"model":"other","choices":[]}'
        self.assertIsNone(dialogue.respond("My back hurts.", [], ""))

    def test_a_failure_looks_again_next_time(self):
        self.look(p1234=READY)
        self.conn.getresponse.side_effect = http.client.BadStatusLine("x")
        self.assertIsNone(dialogue.respond("Hello there.", [], ""))
        self.up = {11434: TAGS}
        self.assertEqual(local.find().name, "Ollama")
