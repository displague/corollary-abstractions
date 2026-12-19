"""Scope, binding and failure controls for the deterministic reader."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from natural_rules import bind  # noqa: E402


def nearest(tokens):
    nouns = [i for i, token in enumerate(tokens) if token == "Q"]
    return {i: min(nouns, key=lambda q: abs(i - q))
            for i, word in enumerate(tokens) if word in {"F", "S", "P", "G"}}


class NaturalRulesTests(unittest.TestCase):
    def test_controls_honor_cue_order(self):
        cases = [
            ("INSTEAD G Q SEP F Q", {4: 5}),
            ("G Q INSTEAD G Q", {0: 1}),
            ("NOT F Q SEP F Q", {4: 5}),
            ("Q BE NOT P BUT Q S", {6: 5}),
            ("DROP PREP F Q SEP ASK T IF Q S", {9: 8}),
            ("Q S SEP DROP SEP F Q", {5: 6}),
            ("Q S SEP CORRECT Q S", {5: 4}),
            ("I P Q SEP CORRECT SEP F", {6: 2}),
        ]
        for text, expected in cases:
            tokens = tuple(text.split())
            with self.subTest(text=text):
                self.assertNotEqual(nearest(tokens), expected)
                self.assertEqual(bind(tokens), expected)
                padded = tuple(x for word in tokens for x in ("OTHER", word))
                self.assertEqual(bind(padded), {2*v+1: 2*q+1 for v, q in expected.items()})

    def test_bare_exclusions_and_fixed_inputs(self):
        for text, expected in [
            ("F Q SEP NOT Q", {0: 1}),
            ("Q SEP NOT Q SEP S", {5: 0}),
            ("NOT Q BUT Q S", {4: 3}),
            ("HOLD Q FIX AND F Q", {4: 5}),
            ("Q S AND Q BE HOLD FIX", {1: 0}),
            ("IF FIX Q SEP I P Q SEP ASK T", {5: 6}),
            ("INSTEAD G Q SEP I F", {5: 2}),
        ]:
            with self.subTest(text=text):
                self.assertEqual(bind(tuple(text.split())), expected)

    def test_multiple_changes_and_unsupported_readings(self):
        for text, expected in [
            ("ASK T IF Q BE P AND F Q", {5: 3, 7: 8}),
            ("F Q AND Q S AND I P Q", {0: 1, 4: 3, 7: 8}),
            ("F Q AND Q BE FIX AND Q S", {0: 1, 8: 7}),
            ("ASK T", None),
            ("F T", None),
            ("NOT F Q", None),
            ("F Q AND Q S AND F T", None),
        ]:
            with self.subTest(text=text):
                self.assertEqual(bind(tuple(text.split())), expected)
