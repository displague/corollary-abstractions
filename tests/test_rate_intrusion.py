"""Check control denominators, frozen hashes and boundary behavior with no raw data."""
import importlib.util
import json
from pathlib import Path
import unittest

RESULTS = Path(__file__).resolve().parents[1] / "experiments" / "results"


class IntrusionTests(unittest.TestCase):
    def test_denominators_and_frozen_checkpoints(self):
        report = json.loads((RESULTS / "rate_intrusion.json").read_bytes())
        coverage = json.loads((RESULTS / "word_problem_coverage.json").read_bytes())[report["source"]]
        frozen = json.loads((RESULTS / "rate_grammar.json").read_bytes())["readers"]
        self.assertEqual(report["revision"], coverage["revision"])
        self.assertEqual(report["counts"]["all"]["rows"], coverage["rows"])
        self.assertEqual(report["counts"]["rate_and_duration"]["rows"],
                         coverage["by_row"]["rate_and_duration"])
        self.assertEqual(set(report["readers"]), set(frozen))
        for name, result in report["readers"].items():
            if name != "rules":
                self.assertEqual(result["sha256"], frozen[name]["sha256"])
            for group, count in report["counts"].items():
                self.assertEqual(count["rows"], count["empty"] + count["over_limit"] + count["eligible"])
                self.assertLessEqual(result[group]["proposals"], count["eligible"])
                self.assertLessEqual(result[group]["changed_schedule"], result[group]["proposals"])

    @unittest.skipUnless(importlib.util.find_spec("torch") and importlib.util.find_spec("pyarrow"),
                         "Synthetic reader control needs PyTorch and PyArrow")
    def test_complete_text_boundary_and_fresh_plan(self):
        import pyarrow as pa
        from experiments import rate_intrusion as probe

        at_limit = "cat " * (probe.grammar.LIMIT - 5) + "daily for two days?"
        counts, rows = probe.select(pa.array([None, at_limit, at_limit + "!"]))
        self.assertEqual(counts["all"], dict(rows=3, empty=1, over_limit=1, eligible=1))
        self.assertEqual(counts["rate_and_duration"]["eligible"], 1)
        self.assertEqual([text for text, _ in rows], [at_limit])
        for _ in range(2):
            self.assertEqual(probe.attempt("Scratch that.", None), (True, True))
        self.assertEqual(probe.attempt("What are triangles?", None), (False, False))
