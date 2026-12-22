"""The order intervention changes only complete sentence order."""

from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional qualifier replay")
class QualifierOrderTests(unittest.TestCase):
    def setUp(self):
        import qualifier_order
        self.order = qualifier_order

    def test_swap_is_reversible_and_preserves_punctuation(self):
        swap = self.order.swap
        a = "The pool is dry. Sal's jar holds 6 beans."
        b = "Sal's jar holds 6 beans. The pool is dry."
        self.assertEqual(swap(a), b)
        self.assertEqual(swap(b), a)
        for bad in ("One.", "One. Two", "One. Two. Three.", "One. ."):
            with self.assertRaises(ValueError):
                swap(bad)

    def test_all_original_alternatives_and_report_swaps_keep_frame_and_amount(self):
        order = self.order
        groups = json.loads(order.earlier.CASES.read_bytes())
        before = order.earlier.diagnostic(groups)
        for cases in groups.values():
            for case in cases:
                for key, texts in case["pairs"].items():
                    reverse = [order.swap(t) for t in texts]
                    self.assertEqual([order.swap(t) for t in reverse], texts)
                    if key == "report":
                        for t, r in zip(texts, reverse, strict=True):
                            for name in case["people"]:
                                self.assertEqual(t.count(name), r.count(name))
                    case["pairs"][key] = reverse
        after = order.earlier.diagnostic(groups)
        self.assertEqual(after["counts"], before["counts"])
        self.assertEqual(after["counts"]["tie"], 96)
        for key, shapes in before["rows"].items():
            for a, b in zip(shapes, after["rows"][key], strict=True):
                self.assertEqual(a["length"], b["length"])
                self.assertNotEqual(a["number"], b["number"])

    def test_changed_cases_block_the_replay(self):
        with (patch.object(self.order, "digest_lf", return_value="changed"),
              patch.object(self.order.trial, "run") as run):
            with self.assertRaises(ValueError):
                self.order.run()
            run.assert_not_called()
