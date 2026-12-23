"""Generated controls for two-turn evaluation. No checkpoint or benchmark input."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class GradingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import typed_request
            from experiments import count_source_reference as ref
            replay = Mock(typed=typed_request, capture=Mock(reference=ref), old=Mock(code=str))
            with patch.dict(sys.modules, typed_replay=replay):
                import typed_addresses
        cls.g = typed_addresses.grade
        cls.replace = staticmethod(typed_addresses.replace_people)

    def setUp(self):
        self.pair = ["Dex has 23 coats and 7 hats.", "How many more coats than hats does Dex have?"]
        self.key = dict(value=16, op="subtract", owner="Dex", slots=[0, 1], reason="difference")
        self.unknown = dict(value=None, op="none", owner="Pip", slots=[], reason="unknown")

    def test_operand_and_owner_audit(self):
        self.g.verify(self.pair, self.key)
        for bad in (dict(slots=[1, 0]), dict(slots=[-1, 1]), dict(owner="Liz"),
                    dict(slots=[True, 1]), dict(value=None)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.g.verify(self.pair, dict(self.key, **bad))
        trace = dict(kind="program", op="subtract", slots=[0, 1], total=16,
                     prior=True, source=self.pair[0])
        self.assertTrue(self.g.sources(trace, self.pair, self.key, None))
        for wrong in (dict(prior=False), dict(slots=[1, 0]), dict(source="other")):
            self.assertFalse(self.g.sources(dict(trace, **wrong), self.pair, self.key, None))

    def test_unsupported_booleans_and_cuts_cannot_complete_a_pair(self):
        keys = [self.key, self.unknown]
        for refusal, cut, pairs in [("Unknown", False, [1]), ("True", False, []),
                                    ("Unknown", True, []), ("16", False, []), ("", False, [])]:
            rows = [dict(replies=[s], ns=1, cuts=[c]) for s, c in (("16", False), (refusal, cut))]
            review = {self.g.old.code("16"): 16, self.g.old.code(refusal): 16 if refusal == "16" else None}
            verdict = self.g.readings(rows, keys, self.g.REFERENCE.decode, review, False)
            for kind in ("strict", "reviewed"):
                self.assertEqual(verdict[kind]["confirmed_pairs"], pairs)
                self.assertEqual(verdict[kind]["unsupported"], [2] if refusal == "16" else [])

    def test_oracle_controls_only_correct_positions(self):
        normal = self.g.typed.roles
        words = ("dex", "has", "3", "dogs", "for", "pip")
        positions = {words: [0, 5]}
        tags = [0, 0, 0, 0, 0, 0]
        votes = Mock(return_value=[(True, tags)]*3)
        self.assertIsNone(self.replace(normal, positions, "oracle")(words, votes, 4))
        self.assertIsNone(self.replace(normal, positions, "require")(words, votes, 4))
        self.assertIsNotNone(self.replace(normal, positions, "observed")(words, votes, 4))
        accepted = words[:-1]+("dex",)
        votes.return_value = [(False, tags)]*3
        self.assertIsNone(self.replace(normal, {accepted: [0, 5]}, "oracle")(accepted, votes, 4))
        votes.return_value = [(True, tags[:-1]+[k]) for k in (0, 1, 2)]
        self.assertIsNone(self.replace(normal, {accepted: [0, 5]}, "oracle")(accepted, votes, 4))
        votes.return_value = [(True, tags[:-1]+[3])]*3
        self.assertEqual(self.replace(normal, positions, "oracle")(words, votes, 4)["target"], [5])
        self.assertFalse(any(tags))
