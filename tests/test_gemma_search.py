"""ADR 0082 control checks, no model or network required."""
import json
from math import ceil, isfinite
from pathlib import Path
from statistics import median
import unittest

from experiments import gemma_search as study


def read(name):
    return json.loads((Path(study.__file__).parent / "results" / f"{name}.json").read_bytes())


class GemmaSearchTests(unittest.TestCase):
    def test_equal_total_can_hide_replaced_questions(self):
        before = {"targets": {"a": {"dense": {"rank": 5}}, "b": {"dense": {"rank": 6}}}}
        after = {"a": {"rank": 6}, "b": {"rank": 5}}
        self.assertEqual(study.compare(after, before, 5), dict(hits=1, gained=["b"], lost=["a"]))

    def test_same_frozen_data_and_recomputed_metrics(self):
        baseline = read("dictionary_search")
        for name, device in (("gemma_search", "cpu"), ("gemma_gpu", "cuda")):
            run = read(name)
            self.assertEqual(run["source_sha256"], baseline["source_sha256"])
            self.assertEqual(run["probes_sha256"], study.PROBES)
            self.assertEqual(run["device"], device)
            self.assertEqual(run["dtype"], "float32")
            for model, revision, dims in (("minilm", study.prior.REVISION, {"384"}),
                                          ("gemma", study.REVISION, {"128", "256", "512", "768"})):
                result = run[model]
                self.assertEqual(result["revision"], revision)
                self.assertEqual(set(result["widths"]), dims)
                times = result["query_ms"]
                self.assertEqual(len(times), len(baseline["targets"]))
                self.assertTrue(all(t > 0 and isfinite(t) for t in times))
                self.assertEqual(result["median_ms"], median(times))
                self.assertEqual(result["p95_ms"], sorted(times)[ceil(.95*len(times))-1])
                for width, data in result["widths"].items():
                    self.assertEqual(data["vector_bytes"], 4*int(width)*baseline["entries"])
                    rows = data["targets"]
                    self.assertEqual(set(rows), set(baseline["targets"]))
                    for target, row in rows.items():
                        self.assertTrue(1 <= row["rank"] <= baseline["entries"])
                        self.assertEqual(row["first"] == target, row["rank"] == 1)
                        if model == "minilm":
                            self.assertEqual(row, baseline["targets"][target]["dense"])
                    for key, cutoff in (("first", 1), ("five", 5)):
                        expected = study.compare(rows, baseline, cutoff)
                        for change in ("gained", "lost"):
                            self.assertCountEqual(expected[change], data[key][change])
                        self.assertEqual(expected["hits"], data[key]["hits"])
                    roles = data["reversals"]
                    self.assertEqual(set(roles["margins"]), set(study.VERBS))
                    pairs = list(roles["margins"].values())
                    self.assertTrue(all(len(pair) == 2 for pair in pairs))
                    self.assertEqual(roles["correct"], sum(v > 0 for pair in pairs for v in pair))
                    self.assertEqual(roles["ties"], sum(pair.count(0) for pair in pairs))
                    self.assertEqual(roles["strict_pairs"], sum(min(pair) > 0 for pair in pairs))
