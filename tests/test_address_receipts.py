"""Recheck the two retained native runs even without a toolchain or saved models."""
import json
from pathlib import Path
import unittest


class NativeReceipts(unittest.TestCase):
    def test_public_digests_and_timed_predictions_survive_repetition(self):
        root = Path(__file__).resolve().parents[1] / "experiments/results"
        runs = json.loads((root / "address_runtime.json").read_bytes())
        public = json.loads((root / "question_order.json").read_bytes())["tiny"]["svamp"]
        a, b = (runs[t]["results"] for t in ("first", "repeat"))
        self.assertEqual(set(a), set(b))
        self.assertEqual(set(b), set(public))
        self.assertEqual(len(a), 9)
        for name, row in b.items():
            self.assertEqual(row["batch"], {k: public[name][k]["decisions_sha256"] for k in ("raw", "count")})
            for field in ("qualification", "decisions", "calls", "parity", "retries"):
                self.assertEqual(a[name][field], row[field])
            parity = row["parity"]
            self.assertEqual(row["calls"], 1048)
            self.assertEqual(row["calls"], parity["inputs"])
            self.assertEqual(row["retries"], parity["near_ties"])
            self.assertEqual(parity["finite"] + parity["masked"], row["calls"] * 400)
            self.assertLessEqual(parity["max_error"], 1e-4)
            for decoder in ("raw", "count", "guarded_raw", "guarded_count"):
                self.assertEqual(parity[decoder+"_mismatches"], 0)
        self.assertEqual(sum(x["retries"] for x in b.values()), 28)
