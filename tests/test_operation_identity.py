"""Exercise the information boundary without any checkpoints or external data."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

from unittest.mock import patch

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
with patch.object(sys, "path", [str(EXPERIMENTS), *sys.path]):
    from operation_identity import anonymous, exchange, replay
    from quantity_literals import NUM, parse


class OperationIdentityTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(EXPERIMENTS), *sys.path]))

    def test_all_words_share_codes_exactly_when_equal_after_masking(self):
        a = parse("5 bricks 8 planks BRICKS")
        b = parse("33 glippets 0 florps glippets")
        self.assertEqual(anonymous(a), (1, 2, 1, 3, 2))
        self.assertEqual(anonymous(a), anonymous(b))
        self.assertNotEqual(anonymous(a), anonymous(parse("5 bricks 8 planks planks")))

    def test_bijective_renames_keep_the_query_link_and_the_contrast(self):
        views, programs, answers = exchange()
        self.assertEqual(programs, ((1, 1, 2), (1, 2, 1)))
        self.assertEqual(answers, (26, -26))
        self.assertEqual(len({t.words for pair in views.values() for t in pair}), 8)
        self.assertEqual(set(views["review"][0].words) - set(views["original"][0].words),
                         {"zivren", "kaizup"})
        expected = tuple(map(anonymous, views["original"]))
        for label, (a, b) in views.items():
            with self.subTest(label=label):
                self.assertEqual((anonymous(a), anonymous(b)), expected)
                changed = [i for i, (u, v) in enumerate(zip(a.words, b.words, strict=True)) if u != v]
                self.assertEqual(len(changed), 1)
                (query,) = changed
                self.assertNotEqual(expected[0][query], expected[1][query])
                for t, ids in zip((a, b), expected, strict=True):
                    self.assertEqual(ids[query], ids[t.words.index(t.words[query])])
                    self.assertLess(t.words.index(t.words[query]), query)

    @unittest.skipUnless(find_spec("torch"), "feature encoding requires torch")
    def test_synthetic_collision_disappears_with_known_tokens_or_changed_repetition(self):
        from operation_reader import _features

        a = parse("Mab sent Zel 8 chips and Zel sent Mab 3 chips. Ask Mab.")
        b = parse("Mab sent Zel 8 chips and Zel sent Mab 3 chips. Ask Zel.")
        c = parse("Mab sent Zel 8 chips and Zel sent Mab 3 chips. Ask Dex.")
        unknown = {NUM: 2}
        known = {NUM: 2, "mab": 3}
        self.assertEqual(_features(a, unknown, False), _features(b, unknown, False))
        self.assertNotEqual(_features(a, known, False), _features(b, known, False))
        self.assertNotEqual(_features(a, unknown, False), _features(c, unknown, False))
        self.assertNotEqual(anonymous(a), anonymous(b))

    @unittest.skipUnless(find_spec("torch"), "feature encoding requires torch")
    def test_replay_checks_inputs_even_if_choices_are_constant(self):
        class Echo:
            vocab = {NUM: 2, "kai": 3}
            blind = False

            def __call__(self, ids, features, positions, addresses):
                return ids

            def predict_many(self, pair):
                return [(0, 0, 1)] * len(pair)

        views, _, _ = exchange()
        result = replay(Echo(), views)
        self.assertEqual(result["original"]["equal_inputs"], [False, True, True, True])
        self.assertFalse(result["original"]["equal_logits"])
        self.assertEqual(result["review"]["equal_inputs"], [True] * 4)
        self.assertTrue(result["review"]["equal_logits"])
        self.assertTrue(result["further_renames_match"])
        Echo.vocab["zivren"] = 4
        with self.assertRaises(ValueError):
            replay(Echo(), views)


if __name__ == "__main__":
    unittest.main()
