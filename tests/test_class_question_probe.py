"""Position changes for the offline BC diagnostic must preserve the claim labels."""

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Claim


@unittest.skipUnless(find_spec("torch"), "optional offline question probe")
class ClassQuestionVariants(unittest.TestCase):
    def test_only_word_placement_and_punctuation_change(self):
        from class_question_probe import variants
        q = Claim("ask", "vidlet", "eggs", None, None, None, "How many eggs can a vidlet generally hold?")
        cases = variants(q)
        self.assertEqual(cases["original"], q)
        self.assertEqual(cases["plain"], replace(q, text="How many eggs can a vidlet hold?"))
        self.assertEqual(cases["initial"], replace(q, text="Generally, how many eggs can a vidlet hold?"))
        for t in ("How many eggs?", "Can a vidlet generally generally hold eggs?"):
            with self.assertRaises(ValueError):
                variants(replace(q, text=t))
