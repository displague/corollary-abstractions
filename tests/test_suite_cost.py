"""Small independent checks of the bit-vector distance shadow."""
from itertools import product
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments"), str(ROOT / "scripts")]
from experiments.suite_cost import bit_distance, SampledDistance
from corpus_analogy_split import _edit, score


class BitDistanceTests(unittest.TestCase):
    def test_sample_mismatch_cannot_turn_into_a_missed_prediction(self):
        for ordinary in (True, False):
            distance = SampledDistance(lambda a, b: 0, ordinary)
            with self.assertRaisesRegex(AssertionError, "distance mismatch"):
                score(lambda q, ctx: distance("a", "b"), [object()], {})
            self.assertEqual(distance.kinds["str"]["calls"], 1)
            with self.assertRaisesRegex(AssertionError, "unexpected sequence"):
                score(lambda q, ctx: distance("a", ("a",)), [object()], {})

    def test_exhaustive_short_sequences(self):
        words = [p for n in range(6) for p in product("ab", repeat=n)]
        failures = 0
        for left, right in product(words, repeat=2):
            expected = _edit(left, right)
            self.assertEqual(bit_distance(left, right), expected)
            self.assertEqual(bit_distance("".join(left), "".join(right)), expected)
            failures += expected != 0
        self.assertGreater(failures, 0)  # constant-zero control

    def test_seeded_multiword_patterns(self):
        for seed in (17, 29, 41):
            rng = random.Random(seed)
            for length in (1, 31, 32, 63, 64, 65, 127, 128, 193):
                left = tuple(rng.choices(("cat", "dog", "π", "😀"), k=length))
                right = tuple(rng.choices(("cat", "dog", "π", "😀"), k=length+7))
                for a, b in ((left, right), (right, left), ("".join(left), "".join(right))):
                    self.assertEqual(bit_distance(a, b), _edit(a, b))

    def test_tie_breaks_and_payload_identity_remain(self):
        left = ("a", "b")
        candidates = [(("a", "c"), 1), (("a",), 2), (("a",), 3)]
        ordinary = min(candidates, key=lambda p: (_edit(left, p[0]), p[0]))
        candidate = min(candidates, key=lambda p: (bit_distance(left, p[0]), p[0]))
        self.assertEqual(ordinary, candidate)
        self.assertEqual(candidate[1], 2)
