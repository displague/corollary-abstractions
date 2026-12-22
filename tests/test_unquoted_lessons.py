"""Language-blind controls for ADR 0048."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch"), "optional experimental readers")
class ControlledLessons(unittest.TestCase):
    def test_punctuation_baseline_cannot_see_endorsement(self):
        from unquoted_lessons import Positions, QUOTED, request
        reader = Positions(frozenset(("says",)), True)
        reader.text = "I don't think 'brels' means 'says'."
        t = request(reader.text)
        proposal = reader.classify(t)
        self.assertEqual(proposal.act, "teach")
        self.assertEqual((t.tokens[proposal.first], t.tokens[proposal.second]), ("brels", "says"))
        reader.text = QUOTED.sub(r"\1", reader.text)
        self.assertEqual(reader.text, "I don't think brels means says.")
        self.assertIsNone(reader.classify(request(reader.text)))

    def test_reverse_roles_without_changing_name_order(self):
        from unquoted_lessons import fixed, request
        for meaning in ("says", "thinks"):
            rows = list(fixed("brels", meaning))
            for i, (f, flags) in enumerate(rows[2:6]):
                self.assertEqual(flags, (meaning == "thinks", i >= 2))
                self.assertEqual([w for w in request(f.text).tokens if w in ("bo", "amy")], ["bo", "amy"])
                self.assertEqual(f.owner, ("amy", "bo")[i % 2])
                self.assertEqual(f.speaker, ("bo", "amy")[i % 2])
                self.assertEqual(f.amount, 7)
            self.assertEqual([f.owner for f, _ in rows[:2]], [f.owner for f, _ in rows[-2:]])
