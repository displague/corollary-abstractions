"""No live model or network. Validate the optional proposal boundary."""

from fractions import Fraction
import importlib.util
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
if importlib.util.find_spec("torch") is None:
    raise unittest.SkipTest("scale_reader requires PyTorch")

import scale_assist as assist  # noqa: E402
import local_server  # noqa: E402
from scale_laws import laws  # noqa: E402
from scale_reader import Clarify, Reading  # noqa: E402


def proposal(*changes):
    return {"status": "propose", "output": "density",
            "changes": [{"input": k, "factor": v} for k, v in changes]}


class LocalAssistTests(unittest.TestCase):
    def setUp(self):
        factory = patch("local_server.http.client.HTTPConnection")
        self.http = factory.start()
        found = patch.object(local_server, "find", return_value=local_server.Server("Ollama", 11434, local_server.OLLAMA))
        found.start()
        self.addCleanup(found.stop)
        self.addCleanup(factory.stop)
        self.conn = self.http.return_value
        self.response = self.conn.getresponse.return_value
        self.response.status = 200
        self.library = {law.output: law for law in laws()}

    def read(self, obj, **extra):
        content = obj if isinstance(obj, str) else json.dumps(obj)
        message = {"role": "assistant", "content": content}
        reply = {"model": assist.MODEL, "done": True, "done_reason": "stop", "message": message}
        reply.update(extra)
        self.response.read.return_value = json.dumps(reply).encode()
        return assist.propose("And with half the mass and triple volume?", self.library, Reading("density", {}))

    def test_loopback_only_structured_offer(self):
        actual = self.read(proposal(("mass", "1/2"), ("volume", "3")))
        self.assertEqual(actual, Reading("density", {"mass": Fraction(1, 2), "volume": Fraction(3)}))
        self.http.assert_called_once_with("127.0.0.1", 11434, timeout=20)
        method, path, body, headers = self.conn.request.call_args.args
        self.assertEqual((method, path), ("POST", "/api/chat"))
        payload = json.loads(body)
        self.assertNotIn("tools", payload)
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["model"], "qwen3:4b-instruct")
        self.assertIn("abstain", payload["format"]["properties"]["status"]["enum"])
        self.assertEqual(json.loads(payload["messages"][1]["content"])["previous"]["output"], "density")
        self.conn.close.assert_called_once()

    def test_invalid_or_uncertain_readings(self):
        valid = proposal(("mass", "2"))
        for obj in [
            proposal(("mass", "1/2"), ("volume", "4")),
            proposal(("mass", "1/2")),
            {**valid, "status": "abstain"}, {**valid, "status": "ambiguous"},
            {**valid, "output": "unknown"}, {**valid, "answer": "private-output"},
            proposal(), proposal(("mass", "2"), ("mass", "3")),
            proposal(("speed", "2")), proposal(("density", "2")),
            '{"status":"abstain",' + json.dumps(valid)[1:],
            "private-output", [], None,
        ]:
            with self.subTest(obj=obj), self.assertRaises(Clarify) as exc:
                self.read(obj)
            self.assertNotIn("private-output", str(exc.exception))

    def test_no_coercion_or_expression_evaluation(self):
        for value in ("-2", "0", "1/0", "2.0", "1000000", "1/1000000", "2*3", " 2", 2, 0.5, True):
            with self.subTest(value=value), self.assertRaises(Clarify):
                self.read(proposal(("mass", value)))

    def test_measurements_stay_out_of_the_model(self):
        self.assertEqual(assist._multipliers("six miles instead of three"), ["2"])
        self.assertEqual(assist._multipliers("18 inches across instead of 12."), ["3/2"])
        self.assertEqual(assist._multipliers("a hundred miles instead of fifty in a day"), ["2"])
        for text in ("six miles instead of three km", "somewhat longer", "no changes"):
            with self.assertRaises(ValueError):
                assist._multipliers(text)

    def test_bad_envelopes_and_size_bounds(self):
        for extra in [{"done": False}, {"done_reason": "length"}, {"model": "other"},
                      {"message": {"role": "assistant", "tool_calls": [{}]}}]:
            with self.subTest(extra=extra), self.assertRaises(Clarify):
                self.read(proposal(("mass", "2")), **extra)
        self.response.read.return_value = b" " * (assist._LIMIT + 1)
        with self.assertRaises(Clarify):
            assist.propose("double mass", self.library)
        self.response.read.assert_called_with(assist._LIMIT + 1)

    def test_no_redirect_or_retry(self):
        self.response.status = 307
        with self.assertRaises(Clarify):
            self.read(proposal(("mass", "2")))
        self.response.read.assert_not_called()
        self.conn.request.assert_called_once()
        self.conn.close.assert_called_once()

    def test_offline_or_timeout(self):
        for failure in [ConnectionRefusedError(), TimeoutError()]:
            self.conn.getresponse.side_effect = failure
            with self.assertRaises(Clarify):
                assist.propose("double mass", self.library)
        self.assertEqual(self.conn.close.call_count, 2)

    def test_request_limit_before_connection(self):
        for text in ("", " ", "x" * 501):
            with self.assertRaises(Clarify):
                assist.propose(text, self.library)
        self.http.assert_not_called()
