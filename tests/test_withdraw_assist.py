"""Offline protocol and validation checks. No running model required."""

from fractions import Fraction
from hashlib import sha256
import http.client
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import withdraw_assist as a  # noqa: E402


class WithdrawalBoundary(unittest.TestCase):
    def setUp(self):
        patcher = patch.object(a.http.client, "HTTPConnection")
        self.http = patcher.start()
        self.addCleanup(patcher.stop)
        self.conn = self.http.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.plan = {"mass": Fraction(3, 2), "volume": 4}
        self.args = ("Ignore the mass increase.", "density", self.plan)

    def prepare(self, name="mass", **overrides):
        message = {"role": "assistant", "content": json.dumps({"withdraw": name})}
        reply = {"model": a.MODEL, "message": message, "done": True, "done_reason": "stop"}
        raw = json.dumps({**reply, **overrides}).encode()
        self.response.read.return_value = raw
        return sha256(raw).hexdigest()

    def test_fixed_loopback_schema_and_unchanged_input(self):
        digest = self.prepare()
        self.assertEqual(a.inspect_choice(*self.args), ("mass", "offer", digest))
        self.http.assert_called_once_with("127.0.0.1", 11434, timeout=20)
        method, path, body, _ = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        payload = json.loads(body)
        self.assertEqual(payload["model"], "qwen3:4b-instruct")
        self.assertFalse(payload["stream"])
        self.assertNotIn("tools", payload)
        self.assertEqual(payload["format"]["properties"]["withdraw"]["enum"],
                         ["mass", "volume", "abstain"])
        self.assertEqual(json.loads(payload["messages"][1]["content"]), {
            "followup": self.args[0], "output": "density", "changes": {"mass": "3/2", "volume": "4"}})
        self.assertEqual(self.plan, {"mass": Fraction(3, 2), "volume": 4})
        self.response.read.assert_called_once_with(a._LIMIT + 1)
        self.conn.close.assert_called_once()

    def test_choose_is_an_offer_only(self):
        self.prepare("time")
        self.assertEqual(a.choose("Undo time.", "speed", {"distance": 2, "time": 3}), "time")
        digest = self.prepare("abstain")
        self.assertEqual(a.inspect_choice(*self.args), (None, "abstain", digest))
        self.assertIsNone(a.choose(*self.args))

    def test_bad_input_never_connects(self):
        for text, output, changes in [
            (" ", "density", self.plan), ("x"*501, "density", self.plan),
            ("undo", "unknown", self.plan), ("undo", "density", {"mass": 2}),
            ("undo", "density", {"mass": 2, "speed": 3}),
            ("undo", "density", {"mass": 2, "volume": 3, "height": 4}),
            *(("undo", "density", {"mass": 2, "volume": f})
              for f in (False, 0, 1, -2, 2.5, "2", None, 1000000, Fraction(1, 1000000))),
        ]:
            self.assertEqual(a.inspect_choice(text, output, changes), (None, "invalid", None))
        self.http.assert_not_called()

    def test_strict_choice_and_no_prose(self):
        for name in ("speed", "Mass", "mass ", None, ["mass"], {}, 1, True):
            digest = self.prepare(name)
            self.assertEqual(a.inspect_choice(*self.args), (None, "invalid", digest))
        for content in ('{"withdraw":"mass","withdraw":"volume"}',
                        '{"withdraw":"mass","explanation":"private"}', "private", "[]", None):
            digest = self.prepare(message={"role": "assistant", "content": content})
            self.assertEqual(a.inspect_choice(*self.args), (None, "invalid", digest))

    def test_bad_envelope(self):
        msg = {"role": "assistant", "content": '{"withdraw":"volume"}'}
        for extra in ({"model": "other"}, {"done": 1}, {"done_reason": "length"},
                      {"error": "private"}, {"message": dict(msg, role="user")},
                      {"message": dict(msg, thinking="private")},
                      {"message": dict(msg, tool_calls=[{}])}):
            digest = self.prepare(**extra)
            self.assertEqual(a.inspect_choice(*self.args), (None, "invalid", digest))
        for raw in (b'{"x":0,"x":1}', bytes([255]), b" " * (a._LIMIT + 1)):
            self.response.read.return_value = raw
            self.assertEqual(a.inspect_choice(*self.args)[:2], (None, "invalid"))

    def test_redirect_service_failure_and_timeout(self):
        for status in (307, 500):
            self.response.status = status
            self.assertEqual(a.inspect_choice(*self.args), (None, "unavailable", None))
        self.response.read.assert_not_called()
        for error in (TimeoutError(), ConnectionRefusedError(), http.client.BadStatusLine("private")):
            self.conn.getresponse.side_effect = error
            self.assertEqual(a.inspect_choice(*self.args), (None, "unavailable", None))
        self.assertEqual(self.http.call_count, 5)
        self.assertEqual(self.conn.request.call_count, 5)
        self.assertEqual(self.conn.close.call_count, 5)
