"""A pair of opposite descriptions cannot establish their authority."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import report_pair_study as s


class ReportStudy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        a = s.owner.saved()
        r = s.expression.previous.run(a, saved=True)
        e = s.expression.run(a, r, saved=True)
        c = s.prior.run(a, r, e, saved=True)
        cls.data = s.run(a, r, e, c, saved=True)["evidence"]

    def test_retain_original_limits(self):
        old = self.data["claims"]
        self.assertEqual(old["earlier_limits"], list(range(3, 40, 4)))
        self.assertEqual(old["opened"]["structure"]["hits"], [3, 7, 11, 15, 23, 27, 31, 35])
        self.assertEqual(len(old["opened"]["grammar"]["hits"]), 5)

    def test_report_difference_is_not_ambiguity(self):
        d = self.data[s.FRESH]
        self.assertEqual(d["earlier_replies"], [])
        p = d["comparison"]["policies"]
        r = p["structure"]
        self.assertEqual((len(r["strict"]), r["wrong"], len(r["unscored"])), (18, [], 14))
        self.assertEqual(r["different"], d["questions"])
        self.assertEqual(r["false_alarm"], [3, 7, 19, 23, 27, 31])
        self.assertEqual(r["missed_unresolved"], [5, 9, 13, 21])
        self.assertEqual(p["grammar"]["strict"], [23])

    def test_same_amount_wrong_source(self):
        item = self.data[s.FRESH]
        h = s.part("inputs")
        k = s.references(h)[23]
        self.assertEqual(k["values"], [27, 27])
        row = s.expression.previous.expand(item["baseline"], None)["records"]["request"][23]
        v = item["expressions"][23]
        pair = s.readings(item["reports"][23], "structure")
        self.assertTrue(s.strict(h[23], row, v, pair, k))
        self.assertFalse(s.strict(h[23], row, v, pair[::-1], k))
        self.assertFalse(s.strict(h[23], row, v, pair, dict(k, other="Somebody")))
