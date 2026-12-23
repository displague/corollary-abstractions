"""Frozen comparisons, including number matches with incomplete units."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import route_study as study


class RouteStudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous = study.prior.saved()
        cls.report = study.run(cls.previous, saved=True)
        cls.fresh = cls.report["evidence"][study.FRESH]
        cls.evidence = study.expand(cls.fresh["capture"], None)

    def test_reconstruct_all_sealed_records(self):
        self.assertEqual(study.digest(self.evidence), study.SEALED)
        self.assertEqual(study.compact(self.evidence, True), self.fresh["capture"])
        self.assertEqual(len(self.evidence["records"]["request"]), 32)
        self.assertEqual(self.fresh["scores"]["changes"]["actions_request"]["gains"], [0,1,2,3])

    def test_no_credit_for_compound_fragment(self):
        grades = self.fresh["scores"]["arms"]["request"]["review"]
        self.assertEqual(grades["correct"], 9)
        self.assertEqual(grades["both_sources"], [0,1,2,3])
        self.assertEqual(grades["complete"], [0,1])
        self.assertEqual((grades["extra"],grades["questions"]), (0,23))
        self.assertIn(19, [i for i,c in enumerate(grades["outcomes"]) if c == "c"])
        self.assertNotIn(19, self.fresh["scores"]["paths"]["revised"])

    def test_measurement_ignores_owner_order_but_requires_sources(self):
        h = study.part("inputs")[0]
        k = study.references()[0]
        row = self.evidence["records"]["request"][0]
        path = row["routes"]["paths"][row["routes"]["selected"]]
        def match(key):
            return study.route_match(h,key,row["pool"],path)
        self.assertTrue(match(k))
        self.assertTrue(match(dict(k, target=k["other"], other=k["target"])))
        self.assertFalse(match(dict(k, target_source=k["other_source"])))
        self.assertFalse(match(dict(k, rate_source=k["target_source"])))
        self.assertFalse(match(dict(k, unit="other")))

    def test_changed_support_rejected(self):
        data = deepcopy(self.evidence)
        data["records"]["request"][0]["routes"]["selected"] = None
        with self.assertRaisesRegex(ValueError,"sealed"):
            study.evaluate(study.FRESH,data,None,*study.receipts(),external=False)

    def test_no_sharing_with_changed_frozen_reader(self):
        packed = self.report["evidence"]["mixed"]["capture"]
        base = self.previous["evidence"]["mixed"]["capture"]
        evidence = study.expand(packed,base)
        with self.assertRaisesRegex(ValueError,"frozen reader"):
            study.evaluate("mixed",evidence,dict(base, wire="changed"),{}, {},external=False)

    def test_role_request_only_recovers_open_losses(self):
        scores = self.report["evidence"]["mixed"]["scores"]
        self.assertEqual(scores["changes"]["actions_routes"]["losses"], [0,1,10])
        self.assertEqual(scores["changes"]["routes_request"]["gains"], [0,1,10])
        self.assertFalse(self.fresh["scores"]["changes"]["routes_request"]["gains"])
        self.assertEqual(self.fresh["scores"]["paths"]["requests"],
                         {"18":"Repeated", "19":"Equivalent"})
