"""Assert the counterfactual training input differs only at allowed end flags."""
from random import Random
import unittest

from experiments.owner_replay import balanced_fit as study, counted_fit as fit


class BalanceTest(unittest.TestCase):
    def test_every_ending_pattern_occurs_on_the_fixed_draws(self):
        rows = fit.project()
        observed = study.verify_render(rows, fit.vocabulary())
        self.assertEqual(sum(observed.values()), 4*320)
        self.assertEqual(set(observed), {format(k, f"0{n}b") for n in (1, 2, 3) for k in range(2**n)})
        for size in (1, 2, 3):
            for j in range(size):
                part = {k: v for k, v in observed.items() if len(k) == size}
                self.assertLess(abs(sum(v*(2*int(k[j])-1) for k,v in part.items())), .2*sum(part.values()))

    def test_treebank_rows_are_untouched(self):
        sample = fit.Sample(("They", "have", "5", "brass", "rings"), fit.fit.IGNORE, fit.ROLES[2:], 5)
        self.assertEqual(study.RENDER(sample, None), fit.render(sample, None, modifiers=False))

    def test_no_further_random_draws_or_changes_to_other_tokens(self):
        row = fit.Sample("{owner}'s {box} contains {n} {item}.", 0, fit.ROLES)
        left, right = Random(11), Random(11)
        for _ in range(128):
            a, x = fit.render(row, left, modifiers=True)
            b, y = study.RENDER(row, right)
            self.assertEqual((x, left.getstate()), (y, right.getstate()))
            self.assertEqual(a[:x[3]], b[:x[3]])
            self.assertEqual(a[x[2]:], b[x[2]:])
            self.assertTrue(all(t[-1] in ("x", "s") for t in b[x[3]:x[2]]))
        with self.assertRaises(ValueError):
            fit.render(row, right, modifiers=False, balanced=True)
