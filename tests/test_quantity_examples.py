"""Check training data construction independently of any model or evaluation set."""

import re
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from quantity_examples import examples, labeled


class QuantityExamplesTest(unittest.TestCase):
    def test_seed_and_projection(self):
        rows = labeled(seed=9, count=137)
        self.assertEqual(rows, labeled(seed=9, count=137))
        self.assertNotEqual(rows, labeled(seed=10, count=137))
        self.assertEqual([(t, p) for t, p, _ in rows], examples(seed=9, count=137))
        self.assertEqual(examples(count=0), [])

    def test_corpus_and_addresses(self):
        rows = labeled()
        self.assertEqual(len(rows), 4500)
        self.assertEqual(len({t for t, _, _ in rows}), len(rows))
        counts = Counter()
        orders = set()
        dozens = set()
        for text, program, target in rows:
            mentions = re.findall(r"\b(?:\d+|dozen)\b", text.lower())
            nums = [12 if m == "dozen" else int(m) for m in mentions]
            self.assertIn(len(nums), (2, 3, 4), text)
            self.assertEqual(len(set(nums)), len(nums), text)
            self.assertGreater(min(nums), 0, text)
            if program == ("pass",):
                counts["pass"] += 1
                self.assertEqual(target, -1, text)
                continue
            op, i, j, k = program
            self.assertEqual(op, "new", text)
            self.assertTrue(0 <= i < j < len(nums), text)
            self.assertIn(target, (i, j), text)
            if mentions[target] == "dozen":
                dozens.add("target")
            if k == -1:
                counts["product"] += 1
            else:
                counts["ratio"] += 1
                self.assertIn(k, range(len(nums)), text)
                self.assertNotIn(k, (i, j), text)
                total = j if target == i else i
                self.assertEqual(nums[total] % nums[k], 0, text)
                self.assertGreater(nums[total], nums[k], text)
                if mentions[k] == "dozen":
                    dozens.add("divisor")
                if len(nums) == 3:
                    orders.add((target, k, total))
        self.assertEqual(counts, {"pass": 900, "product": 1800, "ratio": 1800})
        self.assertEqual(dozens, {"target", "divisor"})
        self.assertEqual(len(orders), 4)  # Total before/after the rate, either rate order.


if __name__ == "__main__":
    unittest.main()
