"""Check retained comparisons without rebuilding weights or rerunning the GPU."""

import json
from pathlib import Path
import unittest

from experiments.owner_choice.trial import READERS


class RetainedResults(unittest.TestCase):
    def test_action_and_evidence_streams_match(self):
        path = Path(__file__).resolve().parents[1] / "experiments/results/owner_study.json"
        r = json.loads(path.read_bytes())
        self.assertEqual(set(r["native"]), set(READERS))
        self.assertEqual(set(r["standard"]), {*READERS, "nearest", "reference"})
        self.assertEqual([p["name"] for p in r["runs"] if p["exit"]], ["nearest"])
        self.assertEqual(sum(m["meta"]["calls"] for m in r["native"].values()), 55224)
        self.assertEqual(sum(m["meta"]["fallbacks"] for m in r["native"].values()), 0)
        for name in READERS:
            for pop in ("pilot", "fresh"):
                reference = r["standard"][name]["populations"][pop]
                candidate = r["native"][name]["populations"][pop]
                equal = lambda d: {k: v for k, v in d.items() if not k.endswith("_time")}
                self.assertEqual(equal(reference), equal(candidate))
                diagnostic = r["diagnostics"][name][pop]["original_proofs_and_pairs"]
                proofs = reference["proofs"]
                self.assertEqual(diagnostic["original"], [proofs["correct"], proofs["pairs"]])
                self.assertEqual(diagnostic["all"], [420, 45])
                self.assertFalse(proofs["accepted"])
                overlap = r["against_reference"][name][pop]
                for metric, total in (("turns", 420), ("pairs", 45)):
                    self.assertEqual(sum(overlap[metric].values()), total)
                self.assertEqual(len(candidate["wins"]), 420)
                self.assertEqual(candidate["wins"].count("+"), candidate["total"]["correct"])
                self.assertEqual(candidate["original_time"]["requests"] + candidate["total"]["blocked"], 420)
