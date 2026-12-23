"""Protocol-only checks. Do not read study rows, load weights or generate answers."""
from contextlib import nullcontext
from hashlib import sha256
import sys
import unittest
from unittest.mock import Mock, patch

from experiments.owner_choice import reference


class DecodeTests(unittest.TestCase):
    def test_only_complete_answers(self):
        for token, expected in (("0", 0), ("781", 781), ("ASK", "ask"),
                                ("MISSING", "missing"), ("REFUSE", "refuse")):
            with self.subTest(token=token):
                self.assertEqual(reference.decode("  "+token+"\n", False), expected)
                self.assertIsNone(reference.decode(token, True))

    def test_no_partial_or_relaxed_matches(self):
        for raw in ("", " ", "ask", "Ask", "missing", "refuse", "ASK.", "ASK\nREFUSE",
                    "Final: 4", "4 units", "4\n4", "+4", "-4", "4.0", "４", "4/1",
                    "**ASK**", "None", None, 4):
            with self.subTest(raw=raw):
                self.assertIsNone(reference.decode(raw, False))
        self.assertIsNone(reference.decode("ASK", None))


class WrapperTests(unittest.TestCase):
    def setUp(self):
        torch = Mock(inference_mode=nullcontext)
        self.enterContext(patch.dict(sys.modules, {"torch": torch}))
        self.generate = Mock(return_value=[("  RESPONSE\n", False)])
        backend = reference.long_reference
        self.files = self.enterContext(patch.object(backend, "files", return_value={"model": "hash"}))
        self.load = self.enterContext(patch.object(backend, "load", return_value=(self.generate, {
            "revision": backend.REV, "mode": "greedy", "cap": backend.CAP})))

    def test_history_is_verbatim_isolated_and_in_order(self):
        run, meta = reference.load()
        self.assertEqual(meta["system"]["cap"], 192)
        self.assertEqual(meta["files"], {"model": "hash"})
        self.assertEqual(meta["instruction_sha256"], sha256(meta["instruction"].encode()).hexdigest())
        lines = [" First. ", "Second.", "Detour."]
        self.assertEqual(run(lines, "Current?", ("Earlier?", " Prior response. ")), ("RESPONSE", False))
        self.generate.assert_called_once_with([[
            {"role": "system", "content": reference.INSTRUCTION},
            {"role": "user", "content": " First. \nSecond.\nDetour.\nEarlier?"},
            {"role": "assistant", "content": " Prior response. "},
            {"role": "user", "content": "Current?"},
        ]])
        self.assertEqual(lines, [" First. ", "Second.", "Detour."])
        self.generate.return_value = [("ASK", True)]
        self.assertEqual(run(["Separate."], "New?", None), ("ASK", True))
        self.generate.assert_called_with([[
            {"role": "system", "content": reference.INSTRUCTION},
            {"role": "user", "content": "Separate.\nNew?"},
        ]])
        self.load.assert_called_once()

    def test_offline_even_during_generation(self):
        import socket

        def forbidden(*args):
            with socket.socket() as s:
                s.connect(("127.0.0.1", 1))

        self.load.side_effect = forbidden
        with self.assertRaisesRegex(AssertionError, "offline"):
            reference.load()
        self.load.side_effect = None
        run, _ = reference.load()
        self.generate.side_effect = forbidden
        with self.assertRaisesRegex(AssertionError, "offline"):
            run([], "Current?", None)

    def test_reject_snapshot_change_and_do_not_generate(self):
        self.files.side_effect = [{"model": "before"}, {"model": "after"}]
        with self.assertRaisesRegex(ValueError, "Changed reference"):
            reference.load()
        self.generate.assert_not_called()
