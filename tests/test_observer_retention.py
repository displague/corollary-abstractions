"""The known conversation checks need no learned readers, public files or network."""

import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from experiments.owner_replay import in_chat, observer_retention as study


class StubChat:
    def __init__(self, candidate):
        self.candidate = candidate
        self.scale = SimpleNamespace(assist=False)
        self.local = False
        self.recent = []
        self.basis = None
        self.problems = SimpleNamespace(problem=True, summary=lambda: "16 eggs", share=None)

    def reply(self, text):
        if text == "reset":
            self.recent.clear()
            self.candidate.reset()
            return "Cleared"
        self.recent.append(text)
        return self.candidate.reply(text)


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.suite = SimpleNamespace(QUESTION="Batch?", cleared=lambda chat: not chat.recent)
        self.candidates = []

    def factory(self):
        c = SimpleNamespace(lines=[], last=None, pending=None)
        c.reset = Mock(side_effect=c.lines.clear)

        def reply(text):
            c.lines.append(text)
            if text == self.suite.QUESTION:
                c.last = SimpleNamespace(text="16 eggs")
                return c.last.text
            return "13 eggs, -3 eggs, 1/3 eggs, 160 miles, 14/3, 625 miles."
        c.reply = reply
        self.candidates.append(c)
        return c

    def run_probes(self, factory=None):
        return study.probes(factory or self.factory, StubChat, self.suite, in_chat)

    def test_independent_histories_and_delivered_answers(self):
        results = self.run_probes()
        self.assertEqual(json.loads(json.dumps(results)), results)
        self.assertEqual(len(self.candidates), 3)
        for candidate in self.candidates:
            candidate.reset.assert_called_once_with()
        self.assertEqual([len(report["turns"]) for report in results.values()], [5, 4, 8])
        self.assertEqual(results["runner"]["mentions"], 0)
        self.assertEqual(results["pace"]["mentions"], 1)
        recipe = results["recipe"]
        self.assertEqual((recipe["mentions"], recipe["expected"]), (1, 2))
        self.assertTrue(recipe["turns"][0]["proposed"])
        self.assertNotIn("mentioned", recipe["turns"][1])
        final = recipe["turns"][-1]
        self.assertFalse(final["proposed"])
        self.assertFalse(final["mentioned"])
        self.assertEqual(final["batch"], "16 eggs")
        self.assertIsNone(final["share"])
        self.assertIn("13 eggs", final["reply"])

    def test_rejects_an_unspoken_proposal(self):
        def factory():
            c = self.factory()

            def reply(text):
                c.last = SimpleNamespace(text="60 miles")
                return "Can you clarify?"
            c.reply = reply
            return c

        with self.assertRaisesRegex(ValueError, "Proposal differs"):
            self.run_probes(factory)

    def test_detects_candidate_or_session_residue(self):
        def factory():
            c = self.factory()
            c.reset = Mock()
            return c

        with self.assertRaisesRegex(ValueError, "Retained history"):
            self.run_probes(factory)
        self.suite.cleared = lambda chat: False
        with self.assertRaisesRegex(ValueError, "Chat retained state"):
            self.run_probes()
