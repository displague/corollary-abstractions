"""Offline controls for the optional hypothetical conversation bridge."""

import json
from unittest import TestCase
from unittest.mock import patch

from experiments import local_imagination as bridge
from experiments import local_server


class ImaginationTests(TestCase):
    def setUp(self):
        http = patch.object(local_server.http.client, "HTTPConnection")
        self.addCleanup(http.stop)
        self.connect = http.start()
        found = patch.object(local_server, "find", return_value=local_server.Server("Ollama", 11434, local_server.OLLAMA))
        found.start()
        self.addCleanup(found.stop)
        self.connection = self.connect.return_value
        self.response = self.connection.getresponse.return_value
        self.response.status = 200
        self.history = [("We're painting chairs.", "Which color?")]
        self.problem = "Whole input 20 chairs. Whole output 40 brushes."

    def ask(self, text="What else?", choice=None):
        return bridge.respond(text, self.history, "Sam likes red.", self.problem, choice)

    def messages(self):
        method, url, raw, _ = self.connection.request.call_args.args
        self.assertEqual((method, url), ("POST", "/api/chat"))
        data = json.loads(raw)
        self.assertNotIn("tools", data)
        self.assertFalse(data["stream"])
        self.assertFalse(data["format"]["additionalProperties"])
        return data["messages"]

    def prepare(self, kind, reply="", amount=0, unit="", *, short=False, **extras):
        fields = {"kind": kind, "spoken_reply": reply, **extras}
        if not short:
            fields.update(share_count=amount, share_unit=unit)
        self.response.read.return_value = json.dumps({
            "model": bridge.local.MODEL, "done": True, "done_reason": "stop",
            "message": {"role": "assistant", "content": json.dumps(fields)},
        }).encode()

    def test_talk_keeps_history_and_data_out_of_instructions(self):
        text = "I'd go for a vivid green."
        self.prepare(bridge._TALK, text)
        self.assertEqual(self.ask(), bridge.Decision("talk", reply=text))
        self.connect.assert_called_once_with("127.0.0.1", 11434, timeout=6)
        self.response.read.assert_called_once_with(bridge.local._LIMIT + 1)
        self.connection.close.assert_called_once()
        system, user = self.messages()
        for detail in (self.problem, "Sam likes red.", "Which color?", "What else?"):
            self.assertNotIn(detail, system["content"])
            self.assertIn(detail, user["content"])
        self.assertEqual(self.history, [("We're painting chairs.", "Which color?")])

    def test_quantitative_decisions_carry_no_generated_prose(self):
        self.prepare(bridge._PICK, "I calculated 999 brushes.", 7, "chairs")
        self.assertEqual(self.ask(), bridge.Decision("choose", amount=7, unit="chairs"))
        self.prepare(bridge._ASSIGN, "I saved this.", 3, "chairs")
        self.assertEqual(self.ask("Imagine you painted 3 chairs.", (7, "chairs")),
                         bridge.Decision("assume", amount=3, unit="chairs"))
        self.prepare(bridge._APPLY, "999 brushes.", short=True)
        self.assertEqual(self.ask("How many brushes would that take?", (3, "chairs")),
                         bridge.Decision("calculate"))
        self.prepare(bridge._MATH, "I changed the item.", 42, "chairs")
        self.assertEqual(self.ask("The whole order is 42 chairs."), bridge.Decision("other"))

    def test_only_valid_channels_and_bounded_shares(self):
        for kind in (bridge._ASSIGN, bridge._APPLY, bridge._MATH, "tool", ""):
            self.prepare(kind, amount=3, unit="chairs")
            self.assertIsNone(self.ask())
        for amount, unit in ((0, "chairs"), (-2, "chairs"), (False, "chairs"), (1.1, "chairs"),
                             (10**9, "chairs"), (3, ""), (3, "chairs\n"), (3, "x" * 49)):
            self.prepare(bridge._PICK, amount=amount, unit=unit)
            self.assertIsNone(self.ask())
        self.prepare(bridge._TALK, "Good plan.", tool_calls=[])
        self.assertIsNone(self.ask())

    def test_filters_and_exact_echoes_still_decline(self):
        for reply in ("2 brushes.", "I love painting.", "I'll send the invoice.",
                      "Hi\u202e!", "Which color?"):
            self.prepare(bridge._TALK, reply)
            self.assertIsNone(self.ask())

    def test_malformed_state_and_redirect_do_not_leak_data(self):
        self.assertIsNone(self.ask(choice=("six", "chairs")))
        self.assertIsNone(self.ask(choice=(True, "chairs")))
        self.problem = "x" * 4096
        self.assertIsNone(self.ask())
        self.connect.assert_not_called()
        self.problem = ""
        self.response.status = 302
        self.assertIsNone(self.ask())
        self.response.read.assert_not_called()
        self.connection.close.assert_called_once()
