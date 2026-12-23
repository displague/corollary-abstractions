"""Small synthetic controls for the public-only intermediate comparison."""
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
import intermediate_replay as replay


class IntermediateTests(unittest.TestCase):
    def setUp(self):
        self.tasks = replay.cases.LANGUAGE + replay.cases.FORMAL
        self.pins = {task: ("test", 6, "pin") for task in self.tasks}
        patcher = patch.object(replay.cases.public, "PINS", self.pins)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_oracle_counts_and_per_row_lineage(self):
        lines = {"v028": "ccuuuu", "composed": "ucwucu", "scope_quorum": "ucccuu",
                 "ordered": "ucccuu", "words": "uuwcuu", "open_quorum": "uuwcuc"}
        codes = {name: dict.fromkeys(self.tasks, sequence) for name, sequence in lines.items()}
        result = replay.analyze(codes)
        for row in result["tasks"].values():
            self.assertEqual(row["correct_mask"], [1, 15, 12, 60, 2, 32])
            self.assertEqual(row["oracle"], dict(endpoints=3, all=6, beyond_endpoints=3,
                                                all_four_beyond_endpoints=1, uniquely_v028=1, uniquely_composed=1))
            self.assertEqual(row["beyond_endpoints"], dict(scope_quorum=2, ordered=2, words=1, open_quorum=2))
            self.assertEqual(row["transitions"]["scope_quorum"]["v028"]["lost"], 1)
            self.assertEqual(row["transitions"]["scope_quorum"]["v028"]["gained"], 2)
        self.assertEqual(result["oracle"]["all"], 24)
        with self.assertRaisesRegex(ValueError, "Missing contender"):
            replay.analyze({k: v for k, v in codes.items() if k != "words"})
        codes["words"][self.tasks[0]] = "ccc"
        with self.assertRaisesRegex(ValueError, "Missing outcomes"):
            replay.analyze(codes)

    def test_stream_has_only_value_and_unlabeled_lineage(self):
        chat = SimpleNamespace(candidate=SimpleNamespace(trace={"source": "private", "kind": "program",
                                                              "op": "multiply", "slots": (0, 1), "total": 6},
                                                        decision={"pair": [0, 1]}),
                               path={"ask": True}, basis="private reasoning")
        row = replay.proposal(chat, "two times three?", "6")
        self.assertEqual((row["value"], row["value_type"]), ("6", "number"))
        self.assertEqual(row["lineage"]["operation"],
                         {"kind": "program", "op": "multiply", "slots": (0, 1), "total": 6})
        self.assertNotIn("private", str(row))
        self.assertNotIn("correct", row)
        self.assertEqual(replay.proposal(chat, "formal?", "True")["value_type"], "boolean")
        self.assertIsNone(replay.proposal(chat, "formal?", "unknown")["value"])

    def test_reproduction_refuses_output_and_grade_drift(self):
        codes = dict.fromkeys(self.tasks, "ccwwuu")
        counts = replay.cases.totals(codes)
        expected = {task: dict(counts[task], missing=0, fallbacks=2, outputs_sha256="hash")
                    for task in self.tasks}
        self.assertEqual(replay.verify("words", expected, codes, expected), dict.fromkeys(self.tasks, "hash"))
        actual = deepcopy(expected)
        actual[self.tasks[0]]["outputs_sha256"] = "different"
        with self.assertRaisesRegex(ValueError, "outputs_sha256"):
            replay.verify("words", actual, codes, expected)
        codes[self.tasks[0]] = "ccwuuc"
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            replay.verify("words", expected, codes, expected)


if __name__ == "__main__":
    unittest.main()
