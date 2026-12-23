"""Synthetic controls for supplied owner, head and property addresses."""
import unittest

from experiments.owner_replay.head_addresses import address, check, select


def bin_address(line):
    return address(line, {"owner": "nia", "box": "bin"}, "now")


RED = bin_address("Nia's red bin holds 5 bolts.")
BLUE = bin_address("Nia's blue bin holds 8 bolts.")
REQUEST = bin_address("How many bolts are in Nia's RED bin?")


class HeadAddressesTest(unittest.TestCase):
    def check_methods(self, records, request, *, simple=None, local=None, ties=None, recent=None):
        for method, expected in (("simple", simple), ("local", local), ("ties", ties), ("recent", recent)):
            with self.subTest(method=method):
                self.assertEqual(select(records, request, method), expected)

    def test_preceding_word_is_casefolded_and_matches_a_whole_head(self):
        line = "Nia's binoculars are in the GREEN BiN."
        self.assertEqual(address(line, {"owner": "NIA", "box": "BIN"}, "limit"),
                         ("nia", "bin", "limit", "green"))
        self.assertEqual(bin_address("Nia filled the bin."), ("nia", "bin", "now", "the"))

    def test_missing_repeated_and_non_word_predecessors_give_no_local_evidence(self):
        for line in ("Where is it?", "Bin for Nia", "Nia: bin", "Nia 3 bin",
                     "A red bin beside a blue BIN"):
            with self.subTest(line=line):
                query = bin_address(line)
                self.assertEqual(query, ("nia", "bin", "now", None))
                self.check_methods([(4, RED), (9, BLUE)], query, recent=9)
                self.check_methods([(4, query)], query, simple=4, ties=4, recent=4)

    def test_swapping_sources_changes_recency_but_preserves_local_identity(self):
        records = [(0, RED), (9, BLUE)]
        self.check_methods(records, REQUEST, local=0, ties=0, recent=9)
        self.check_methods(records[::-1], REQUEST, local=0, ties=0, recent=0)

    def test_missing_source_modifier_cannot_establish_a_local_match(self):
        incomplete = bin_address("Bin assigned to Nia contains 5 bolts.")
        self.check_methods([(4, incomplete)], REQUEST, simple=4, ties=4, recent=4)
        self.check_methods([(4, incomplete), (9, BLUE)], REQUEST, recent=9)

    def test_withholding_correct_source_exposes_false_selections(self):
        self.check_methods([(9, BLUE)], REQUEST, simple=9, ties=9, recent=9)
        self.check_methods([], REQUEST)

    def test_intervening_adjective_changes_only_the_immediate_word(self):
        edited = bin_address("How many bolts are in Nia's red metal bin?")
        self.assertEqual(edited, ("nia", "bin", "now", "metal"))
        self.check_methods([(4, RED)], edited, simple=4, ties=4, recent=4)
        self.check_methods([(4, RED), (9, BLUE)], edited, recent=9)

    def test_shared_local_word_and_repeated_sources_remain_ambiguous(self):
        first = bin_address("Nia's red metal bin contains 5 bolts.")
        second = bin_address("Nia's blue metal bin contains 8 bolts.")
        request = bin_address("Count the bolts in Nia's blue metal bin.")
        self.check_methods([(4, first), (9, second)], request, recent=9)
        self.check_methods([(4, RED), (9, RED)], REQUEST, recent=9)

    def test_all_methods_require_the_same_owner_head_and_property(self):
        others = [(6, ("rae", "bin", "now", "red")),
                  (8, ("nia", "crate", "now", "red")),
                  (10, ("nia", "bin", "limit", "red"))]
        self.check_methods(others, REQUEST)
        self.check_methods([(4, RED), *others], REQUEST, simple=4, local=4, ties=4, recent=4)

    def test_unknown_method_cannot_silently_fall_back_to_simple(self):
        with self.assertRaises(ValueError):
            select([(4, RED)], REQUEST, "unknown")

    def test_check_counts_stories_and_rejects_incomplete_or_bad_keys(self):
        story = dict(id=1, facts=["red bin", "blue bin"], branches=["blue bin"]*4,
                     questions=["red bin", "blue bin"])
        key = dict(id=1, kind="now", target=1, facts=[dict(owner="nia", box="bin")]*2)
        stats = check([story], [key])["collision"]
        for mode in ("original", "reversed"):
            self.assertEqual(stats[mode]["local"]["stories"], dict(total=1, all_six=1))
            self.assertEqual(stats[mode]["recent"]["stories"]["all_six"], 0)
            self.assertEqual(stats[mode]["simple"]["proposal"]["abstained"], 4)
        self.assertEqual(stats["missing"]["local"]["question"]["abstained"], 2)
        self.assertEqual(stats["missing"]["ties"]["proposal"]["wrong"], 4)
        for target in (-1, True, 2):
            with self.assertRaises(ValueError):
                check([story], [dict(key, target=target)])
        with self.assertRaises(ValueError):
            check([story, story], [key, key])
        with self.assertRaises(ValueError):
            check([dict(story, branches=[])], [key])
