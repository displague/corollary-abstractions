"""Synthetic checks for the paired modifier and capitalization controls in ADR 0056."""

from copy import deepcopy
from importlib.util import find_spec
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request
from report_vocabulary import Gap


def example():
    turns = ["Amy's vidlet holds 5 beads.", "Bo's vidlet holds 8 beads.",
             "At noon, Bo vreks Amy's vidlet holds 7 beads.",
             "At noon, Bo's vidlet holds 7 beads, Amy vreks.",
             "How many beads fit in Amy's vidlet?", "How many beads fit in Bo's vidlet?",
             "How many beads fit in a vidlet?", "Amy's vidlet contains 7 beads.",
             "Bo places 7 beads in Amy's vidlet.", "Bo says Amy's vidlet holds 7 beads.",
             "Amy's vidlet cannot hold 7 beads.", "Amy's vidlet might hold 7 beads."]
    return dict(people=["Amy", "Bo"], name="vidlet", unit="beads", word="vreks",
                limits=[5, 8, 7], adverb="quietly", turns=turns)


@unittest.skipUnless(find_spec("torch"), "optional adjacency scoring")
class NameAdjacencyTests(unittest.TestCase):
    def test_paired_counts_keep_each_failure_and_each_gain(self):
        from name_adjacency import transitions

        def group(mask):
            rows = [{"pair": [{"exact": True}, {"exact": ok}]} for ok in mask]
            sessions = [[[{"complete": True}, {"complete": True}],
                         [{"complete": True}, {"complete": ok}]] for ok in mask]
            return {"toy": {"isolated": {"rows": rows}, "sessions": {"rows": sessions}}}

        for section in ("isolated", "sessions"):
            result = transitions(group([True, True, False, False]),
                                 group([True, False, True, False]), section)
            self.assertEqual(result, dict(both=["toy1"], lost=["toy2"],
                                          gained=["toy3"], neither=["toy4"]))

    def setUp(self):
        from name_adjacency import Adjacent
        self.reader = Adjacent({"says": 3, "holds": 4})

    def test_shortcut_depends_on_adjacency_even_for_a_physical_action(self):
        turns = example()["turns"]
        for index in (2, 3):
            turn = request(turns[index])
            self.assertEqual(self.reader.classify(turn), Gap(turn.tokens.index("vreks")))
        self.assertEqual(self.reader.classify(request(turns[8])), Gap(1))
        self.assertIsNone(self.reader.classify(request(turns[9])))

    def test_no_guess_for_missing_ambiguous_or_ineligible_candidates(self):
        for text in ("Bo says Amy's vidlet holds 7 beads.",
                     "Bo Vreks Amy's vidlet holds 7 beads.",
                     "Bo vrek Amy's vidlet holds 7 beads.",
                     "bo vreks Amy's vidlet holds 7 beads.",
                     "Bo, vreks Amy's vidlet holds 7 beads.",
                     "Bo vreks and Amy zleps a limit of 7 beads.",
                     "Bo vreks a limit of 7 beads and then vreks it again.",
                     "vreks a limit of 7 beads for Amy",
                     f"Bo {'z'*48}s a limit of 7 beads."):
            with self.subTest(text=text):
                turn = request(text)
                self.assertIsNotNone(turn)
                self.assertIsNone(self.reader.classify(turn))

    def test_four_conditions_change_only_the_designated_turns_without_mutating_source(self):
        from name_adjacency import variant
        case = example()
        original = deepcopy(case)
        modified_turns = {
            2: "At noon, Bo quietly vreks Amy's vidlet holds 7 beads.",
            3: "At noon, Bo's vidlet holds 7 beads, Amy quietly vreks.",
            8: "Bo quietly places 7 beads in Amy's vidlet.",
            9: "Bo quietly says Amy's vidlet holds 7 beads.",
        }
        for modified, lower in product((False, True), repeat=2):
            with self.subTest(modified=modified, lower=lower):
                result = variant(case, modified=modified, lower=lower)
                expected = deepcopy(original)
                for j, changed in modified_turns.items():
                    line = changed if modified else original["turns"][j]
                    expected["turns"][j] = line.lower() if lower else line
                self.assertIsNot(result, case)
                self.assertEqual(result, expected)
                self.assertEqual(case, original)
                for j in (2, 3, 8, 9):
                    turn = request(result["turns"][j])
                    if modified or lower or j == 9:
                        self.assertIsNone(self.reader.classify(turn))
                    else:
                        word = "places" if j == 8 else "vreks"
                        self.assertEqual(self.reader.classify(turn), Gap(turn.tokens.index(word)))

    def test_modifier_follows_the_subject_in_reversed_name_order(self):
        from name_adjacency import variant
        case = example()
        case["turns"][2] = "Amy's vidlet holds 7 beads, Bo vreks."
        case["turns"][3] = "Amy vreks Bo's vidlet holds 7 beads."
        case["turns"][9] = "Amy's vidlet holds 7 beads, Bo says."
        turns = variant(case, modified=True, lower=False)["turns"]
        self.assertEqual(turns[2], "Amy's vidlet holds 7 beads, Bo quietly vreks.")
        self.assertEqual(turns[3], "Amy quietly vreks Bo's vidlet holds 7 beads.")
        self.assertEqual(turns[9], "Amy's vidlet holds 7 beads, Bo quietly says.")

    def test_rejects_invalid_modifier_and_missing_or_ambiguous_subject(self):
        from name_adjacency import variant
        for modifier in ("Quietly", "very quietly", ""):
            with self.subTest(modifier=modifier), self.assertRaises(ValueError):
                variant(dict(example(), adverb=modifier), modified=True, lower=False)
        for line in ("JoBo places 7 beads in Amy's vidlet.",
                     "Bo tells Bo to place 7 beads in Amy's vidlet."):
            case = example()
            case["turns"][8] = line
            original = deepcopy(case)
            with self.subTest(line=line), self.assertRaises(ValueError):
                variant(case, modified=True, lower=True)
            self.assertEqual(case, original)
