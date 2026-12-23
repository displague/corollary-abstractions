"""Use the frozen measurements with no library, models, corpus or live runner."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import mixed_checks as checks


class SplitMeasurements(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = checks.saved()
        cls.opened = cls.report["evidence"]["open"]
        cls.records = cls.opened["capture"]["records"]
        cls.inputs = checks.inputs("open")

    def test_first_capture_keeps_the_fresh_failure(self):
        fresh = self.report["evidence"]["independent"]
        self.assertEqual(fresh["arms"]["review"]["gaps"], {"quantity": 12, "unit": 8, "person": 4})
        for arm in fresh["arms"].values():
            self.assertEqual((arm["correct"], arm["unscored"], arm["withheld"]), (0, 19, 5))
        trial = self.opened["arms"]
        self.assertEqual(trial["review"]["complete"], [0, 4, 5])
        self.assertEqual(trial["review"], trial["direct"])
        self.assertEqual(trial["order"]["extra"], 1)
        self.assertEqual(len(self.opened["checks"]), 28)

    def test_equal_amount_owner_swap_is_detected(self):
        rec = deepcopy(self.records[10]["original"])
        a, b = rec["answers"][2]
        a[1:], b[1:] = b[1:], a[1:]
        rec["answers"][3] = deepcopy([a, b])
        with self.assertRaisesRegex(ValueError, "swapped amount provenance"):
            checks.audit(self.inputs[10], rec)

    def test_corrupt_receipt_or_evidence_cannot_replay(self):
        row = deepcopy(self.records[8]["original"])
        row["traces"][1]["removed"].pop()
        with self.assertRaisesRegex(ValueError, "alternative"):
            checks.audit(self.inputs[8], row)
        data = deepcopy(self.report)
        data["evidence"]["independent"]["arms"]["review"]["correct"] = 19
        with self.assertRaisesRegex(ValueError, "changed split"):
            checks.validate(data)

    def test_spurious_owners_and_wrong_numbers_are_refused(self):
        row = deepcopy(self.records[1]["original"])
        pair = deepcopy(row["answers"][2])
        pair[0][2] += 1
        with self.assertRaisesRegex(ValueError, "conversion"):
            checks.values(self.inputs[1], row, pair)
        pair[0][0] = pair[1][0]
        with self.assertRaisesRegex(ValueError, "assignment"):
            checks.values(self.inputs[1], row, pair)
        with self.assertRaisesRegex(ValueError, "outside"):
            checks.text(self.inputs[1], [-1, 0, 2])

    def test_order_is_not_a_transfer_predicate(self):
        data = self.report["evidence"]["contrast"]
        first, second = [r["original"]["spoken"][0] for r in data["records"]]
        # In the exchange Eli receives flax, worth 18. Both readings still propose 42.
        self.assertEqual(first, second)
        self.assertIn("42 spoons", second)
