"""A restored edit needs numeric, unit and reader evidence. Never rewrite a live share."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class PriorEditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]/"experiments"), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import grounded_edit
        import quantity_chat
        import quantity_literals
        cls.module = grounded_edit
        cls.chat = quantity_chat
        cls.literals = quantity_literals

    def setUp(self):
        self.original = self.chat.Session(Path("unused"))
        self.original.source, self.original.output = "tiles", "clips"
        self.original.status = "loaded"
        self.original.models = [Mock() for _ in range(3)]
        self.original.native = Mock()
        self.original.links = [Mock() for _ in range(3)]
        text = self.literals.parse("32 tiles use 3 clips for every 4 tiles.")
        self.problem = self.original.problem = self.literals.Problem(text, ("new", 0, 1, 2), 1)
        self.set_vote(0)

    def set_vote(self, slot):
        vote = ("edit", slot, 0)
        self.original.native.consensus.return_value = vote, -1
        for link in self.original.links:
            link.select.return_value = vote

    def propose(self, raw):
        return self.module.alternative(self.original, self.original.problem, raw)

    def test_successful_scratch_vote_preserves_live_state(self):
        result, (text, _) = self.propose("16 tiles replacing 32")
        self.assertEqual(result.text.values, (16, 3, 4))
        self.assertEqual(result.compute()[0], 12)
        self.assertIn("12 clips", text)
        self.assertIs(self.problem, self.original.problem)
        self.assertTrue(all(link.select.called for link in self.original.links))

    def test_ambiguity_mismatch_zero_missing_and_dissent(self):
        for raw in ("16 clips replacing 32", "16 tiles replacing 31", "16 tiles", "32 tiles replacing 32"):
            self.assertIsNone(self.propose(raw))
        self.set_vote(2)
        self.assertIsNone(self.propose("0 tiles replacing 4"))
        self.original.links[-1].select.return_value = ("pass",)
        self.assertIsNone(self.propose("2 tiles replacing 4"))
        self.set_vote(2)
        self.original.problem = self.problem.edited(0, 4)
        self.assertIsNone(self.propose("2 tiles replacing 4"))
        self.original.problem = self.problem
        self.original.links.pop()
        self.assertIsNone(self.propose("2 tiles replacing 4"))

    def test_only_an_unbound_revision_can_use_the_alternative(self):
        session = Mock(path={})
        wrapper = self.module.Problems(self.original, session)
        raw = "16 tiles replacing 32"
        with patch.object(self.module.people_chat.Problems, "apply", return_value="prior"):
            for action in ("allocate", "ask_whole"):
                self.assertEqual(wrapper.apply(self.problem, raw, (), Mock(action=action)), "prior")
            wrapper.shares["user"] = object()
            read = Mock(action="revise")
            self.assertEqual(wrapper.apply(self.problem, raw, (), read), "prior")
            self.assertIs(self.problem, self.original.problem)
            wrapper.shares.clear()
            wrapper.apply(self.problem, raw, (), read)
            self.assertEqual(self.original.problem.text.values, (16, 3, 4))
