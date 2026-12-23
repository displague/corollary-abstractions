"""Frozen CNN role decoding and supplied-span checks. No model files needed."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def report(name):
    return json.loads((ROOT/"results"/(name+".json")).read_bytes())


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class CountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import boundary_counts
            import noun_projection
        cls.boundary = boundary_counts
        cls.projections = noun_projection

    def test_full_entry_precedes_suffix_but_missing_compound_can_change_meaning(self):
        class Index:
            @staticmethod
            def known(term):
                return term in ("dog", "hot dog", "duck")
        self.assertEqual(self.boundary.project("hot dog", "suffix", Index), "hot dog")
        self.assertEqual(self.boundary.project("rubber duck", "suffix", Index), "duck")
        self.assertEqual(self.boundary.project("rubber duck", "whole", Index), "rubber duck")
        self.assertEqual(self.boundary.project("large red rock", "suffix", Index), "large red rock")
        with self.assertRaises(ValueError):
            self.projections.project("bars of soap", "supplied", Index, "bottles")

    def test_explicit_quantity_cannot_disappear_and_tags_cannot_cross_turns(self):
        words = self.boundary.reader.tokens("A stand held 3 blue cups and an apple. Drinks?")
        tags = [0, 0, 0, 1, 2, 2, 0, 1, 2, 0, 3, 0]
        votes = [(True, tags), (True, tags[:]), (False, [0]*len(tags))]
        self.assertEqual(self.boundary.parse(words, votes, 10),
                         ("drinks", ((3, "blue cups"), (1, "apple"))))
        self.assertIsNone(self.boundary.parse(words, votes, 11))
        self.assertIsNone(self.boundary.parse(words, votes, 7))
        votes[1][1][4] = 1
        self.assertIsNone(self.boundary.parse(words, votes, 10))  # three distinct labels
        tags[3] = 0
        self.assertIsNone(self.boundary.parse(words, [(True, tags)]*3, 10))

    def test_whole_vs_projected_at_same_memberships(self):
        class Index:
            @staticmethod
            def known(term):
                return term in ("mugs", "plates", "cups")

            @staticmethod
            def path(term, query):
                return ("abc",) if term == "mugs" and query == "cups" else ()

        rows = [{"proposal": ["cups", [(2, "metal mugs"), (2, "plates")]],
                 "included": [False, True]}]
        old = self.projections.compare(rows, Index, "whole", "whole", {})
        new = self.projections.compare(rows, Index, "suffix", "whole", {})
        self.assertEqual(old["no_answer"], 1)
        self.assertEqual(new["codes"], "a")
        self.assertEqual(new["exact"], 0)


class ReplayTests(unittest.TestCase):
    def test_diagnostic_separates_phrases_and_compound_controls(self):
        replay = report("noun_projection")
        for name, n in (("first", 32), ("second", 24)):
            table = replay[name]
            self.assertEqual(table["grid"]["whole"]["whole"]["pairs"], table["ceiling"]["pairs"])
            for method, row in table["grid"].items():
                for scores in row.values():
                    self.assertEqual(scores["right"]+scores["wrong"]+scores["no_answer"], n)
                    self.assertEqual(len(scores["codes"]), n)
                self.assertEqual(len(table["detail"][method]), n)
        self.assertEqual(replay["second"]["grid"]["suffix"]["suffix"]["pairs"], 10)
        self.assertEqual(replay["compounds"]["suffix"]["counts"]["wrong"], 2)
        self.assertEqual(replay["compounds"]["last"]["counts"]["wrong"], 9)

    def test_separate_repaired_and_new_failures_and_preserve_evidence(self):
        study = report("boundary_counts")["study"]
        selected = study["suffix"]
        self.assertEqual((selected["kept"], selected["removed"], selected["created"]), (24, 75, 17))
        self.assertEqual((selected["repaired"], selected["now_unscored"]), (3, 72))
        self.assertEqual((selected["new_correct"], selected["lost_correct"]), (6, 36))
        for arm in study.values():
            overall = arm["report"]["overall"]
            self.assertEqual(overall["total"], 1750)
            self.assertEqual(arm["removed"]+arm["kept"], 99)
            self.assertEqual(arm["repaired"]+arm["now_unscored"], arm["removed"])
            self.assertEqual(overall["candidate"]["correct"], 723+arm["new_correct"]-arm["lost_correct"])
            self.assertEqual(arm["created"]+arm["kept"], overall["unscored_to_wrong_number"])
            self.assertEqual(arm["report"]["scripts"]["lost"], [])
        for writer in ("earlier", "recent"):
            for mode in ("removed", "split", "joined"):
                self.assertEqual(selected[writer][mode]["digest"], study["torch"][writer][mode]["digest"])
            self.assertEqual(study["single"][writer]["split"]["strict"]["right"], 0)
            self.assertEqual(selected[writer]["removed"]["strict"]["right"], 0)
        self.assertEqual(selected["traces"], study["torch"]["traces"])
        self.assertEqual(selected["recent"]["split"]["strict"]["right"], 13)
        self.assertEqual(selected["recent"]["split"]["supported_pairs"], 2)
        self.assertEqual(selected["earlier"]["split"]["supported_pairs"], 1)
