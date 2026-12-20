"""Independent hand-written examples for the symbolic correction comparator."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from delayed_rules import exclude  # noqa: E402


class DelayedRulesTests(unittest.TestCase):
    def test_explicit_corrections(self):
        for text, room in [
            ("Everything but the kitchen, please.", "kitchen"),
            ("Don't turn the hall lights off.", "hall"),
            ("Actually, don’t switch off the lights in the den.", "den"),
            ("The hall should stay lit.", "hall"),
            ("Leave the den alone.", "den"),
            ("The kitchen can go off, but spare the hall.", "hall"),
            ("Not the kitchen.", "kitchen"),
        ]:
            with self.subTest(text=text):
                self.assertEqual(exclude(text), room)

    def test_two_explicit_shutoffs(self):
        self.assertEqual(exclude("Switch off only the hall and kitchen."), "den")
        self.assertEqual(exclude("The den and hall can go off."), "kitchen")
        self.assertEqual(exclude("Turn the den off and switch off the kitchen."), "hall")

    def test_unclear_or_inconsistent(self):
        for text in ("", "Leave it on.", "The den?", "Skip the hall or the kitchen.",
                     "Leave the hall and den on.", "Except for the hallway and the den.",
                     "Don't leave the kitchen on.", "Keep the den on. Turn off the den.",
                     "Not only the hall.", "Don't turn off anything except the den.",
                     "Turn off the kitchen.", "Maybe keep the hall on."):
            with self.subTest(text=text):
                self.assertIsNone(exclude(text))


if __name__ == "__main__":
    unittest.main()
