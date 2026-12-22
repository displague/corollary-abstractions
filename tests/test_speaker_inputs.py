"""Equal network inputs can still require different addresses."""

from importlib.util import find_spec
import unittest

from tests.test_name_adjacency import example


@unittest.skipUnless(find_spec("torch"), "optional representation analysis")
class SpeakerInputTests(unittest.TestCase):
    def setUp(self):
        from speaker_inputs import pair, separate
        self.pair = pair
        self.separate = separate
        self.case = example()
        self.case["turns"][2] = "Bo vreks that Amy's vidlet might hold 7 beads."

    def test_feature_comparison_uses_actual_owner_input(self):
        j, texts, turns, gold = self.pair(self.case, 6, "thinks")
        self.assertEqual(j, 2)
        self.assertEqual(texts[1], "quietly bo thinks that amy's vidlet might hold 7 beads.")
        self.assertEqual([r.speaker for r in gold], [0, 1])
        self.assertTrue(all(r.tentative and r.possible for r in gold))
        features = self.separate(turns, {}, {"amy", "bo"}, "bo", "quietly")
        self.assertEqual(features, dict(collision=True, known=True, empty=False,
                                        ambiguous=False, suffix=True))
        # A known lexical token already distinguishes the pair.
        self.assertFalse(self.separate(turns, {"quietly": 3}, set(), "bo", "quietly")["collision"])

    def test_names_and_suffix_may_both_fail_to_separate(self):
        self.case["adverb"] = "often"
        _, _, turns, _ = self.pair(self.case, 6, "says")
        result = self.separate(turns, {}, {"amy"}, "bo", "often")
        self.assertTrue(result["collision"])
        self.assertFalse(result["known"] or result["suffix"])

    def test_noninitial_speaker_is_not_force_fitted(self):
        self.assertIsNone(self.pair(example(), 0, "says"))
