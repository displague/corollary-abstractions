"""Synthetic order tests for ADR 0074. Never open the fresh examples."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


def score(**groups):
    return {"direct": {"rows": {
        key: [dict(kind=k, paired=k in items) for k in ("deny", "uncertain", "assume", "report", "reverse")]
        for key, items in groups.items()}}}


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional amount replay")
class OrderTests(unittest.TestCase):
    def test_different_successes_in_each_order_do_not_count(self):
        from amount_trial import paired
        a = score(first=["report", "reverse"], second=["deny"])
        b = score(first=["report", "deny"], second=["reverse"])
        result = paired(a, b)
        self.assertEqual(result["passed"], ["first/report"])
        self.assertEqual(result["counts"]["original_pairs"], 1)
        self.assertEqual(result["counts"]["reports_both_names"], 0)

    def test_extra_report_is_not_an_original_pair(self):
        from amount_trial import paired
        a = score(first=["deny", "uncertain", "assume", "report", "reverse"])
        result = paired(a, a)["counts"]
        self.assertEqual((result["original_pairs"], result["all"], result["reports_both_names"]), (4, 1, 1))

    def test_incomplete_populations_cannot_be_combined(self):
        from amount_trial import paired
        with self.assertRaises(ValueError):
            paired(score(one=["deny"]), score(two=["deny"]))
        with self.assertRaises(ValueError):
            paired(score(), score())
