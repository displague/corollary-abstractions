"""The optimistic controls see a two-token window. The reader sees the entire turn."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch"), "optional speaker comparisons")
class PersonControls(unittest.TestCase):
    def setUp(self):
        from person_trial import example, shortcut
        self.example = example
        self.shortcut = shortcut
        self.case = {"people": ["Ian", "Molly", "Pia"]}
        self.line = "molly often says ian's vidlet holds 9 eggs near pia."

    def test_identity_uses_one_name_not_a_fixed_word_position(self):
        left = self.example(self.case, self.line, "present")
        right = self.example(self.case, self.line.replace("molly often", "often molly"), "present")
        self.assertEqual(self.shortcut("identity", left), 0)
        self.assertEqual(self.shortcut("identity", right), 1)
        self.assertEqual(self.shortcut("suffix", left), 1)
        self.assertEqual(self.shortcut("suffix", right), 0)
        both = self.example(self.case, self.line.replace("often", "quietly"), "present")
        self.assertIsNone(self.shortcut("suffix", both))

    def test_intervention_moves_marks_only_and_can_be_misleading(self):
        full, absent, empty, shift = (self.example(self.case, self.line, m)
                                      for m in ("present", "absent", "empty", "shift"))
        for other in (absent, empty, shift):
            self.assertEqual(other.turn, full.turn)
        self.assertEqual(full.people, {"ian", "molly", "pia"})
        self.assertEqual(absent.people, {"ian", "pia"})
        self.assertFalse(empty.people)
        self.assertIsNone(self.shortcut("identity", absent))
        self.assertEqual(self.shortcut("identity", shift), 1)
        self.assertIsNone(self.example(self.case, "1/2", "present"))

    def test_no_guess_when_a_name_is_also_a_modifier(self):
        c = {"people": ["Ian", "Molly", "Often"]}
        x = self.example(c, self.line, "present")
        self.assertIsNone(self.shortcut("identity", x))
        with self.assertRaises(ValueError):
            self.shortcut("unknown", x)
        with self.assertRaises(ValueError):
            self.example(c, self.line, "irrelevant")
