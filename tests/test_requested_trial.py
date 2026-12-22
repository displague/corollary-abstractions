"""Protect the opened 0091 evidence, especially abstentions and comparison subsets."""
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1]/"experiments"


def load(name):
    return json.loads((HERE/"results"/(name+".json")).read_bytes())


class TrialEvidence(unittest.TestCase):
    def test_candidate_is_scored_on_complete_chat(self):
        data = load("requested_chat")
        old = load("role_chat")
        combined = ""
        lost = 0
        for task, row in old["tasks"].items():
            current = data["tasks"][task]
            self.assertEqual(row["source"], current["source"])
            combined += current["outcomes"]
            lost += sum(a == "c" and b != "c" for a, b in
                        zip(row["outcomes"], current["outcomes"], strict=True))
        self.assertEqual(tuple(combined.count(k) for k in "cwu"), (718, 130, 902))
        self.assertEqual(lost, 1)
        self.assertTrue(all(data["retention"].values()))
        self.assertEqual(data["incorrect_events"], [["changed-unit", 0]])
        self.assertTrue(data["lists"]["control-negation"]["false_number"])

    def test_training_audit_reconciles(self):
        manifest = load("requested_programs")
        stats = manifest["inputs"]
        gsm = stats["gsm"]
        self.assertEqual(gsm["single_groups"], 6)
        self.assertEqual(gsm["single_groups"]+sum(gsm["one_marker_rejections"].values()),
                         gsm["raw_markers"]["1"])
        self.assertEqual(sum(stats["operations"].values()), 3604)
        self.assertEqual(stats["chains"]["two_step_groups"], 487)
        self.assertEqual(len({w["sha256"] for w in manifest["weights"].values()}), 9)
        self.assertFalse(any(name.startswith("corpus") for name in manifest["weights"]))

    @unittest.skipUnless(find_spec("torch"), "Torch needed for the trial adapter")
    def test_paired_scoring_and_numeric_prompt(self):
        with patch.object(sys, "path", [str(HERE), *sys.path]):
            import requested_trial as t
        report = load("requested_trial")
        self.assertEqual(report["cases"], sha256(json.dumps(t.CASES).encode()).hexdigest())
        original = load("requested_reference")
        numeric = load("requested_numeric")
        self.assertEqual(original["files"], numeric["files"])
        self.assertEqual(numeric["cases"], report["cases"])
        self.assertNotEqual(original["instruction"], numeric["instruction"])
        self.assertEqual(t.ref_score(original, "value"), report["value"])
        self.assertEqual(report["value"]["wrong_type"], 14)
        self.assertEqual(report["value"]["pair_numeric"], 2)
        second = t.ref_score(numeric, "value")
        self.assertEqual(second["right"]+second["wrong"]+second["abstain"], 48)
        self.assertEqual([second[k] for k in ("right", "pair_numeric", "false_numbers")], [28, 9, 5])
        svamp = numeric["svamp"]
        self.assertEqual(svamp["source"], report["svamp_source"])
        self.assertEqual(tuple(svamp["outcomes"].count(v) for v in "cwu"), (505, 427, 68))
        self.assertEqual(second["controls"], 8)
        self.assertEqual(len(t.same_facts()), 21)
        controls = load("requested_controls")
        self.assertEqual(len(controls["equal"]), 12)
        for key, row in controls["results"].items():
            self.assertEqual(row["raw_equal"], 0)
            if key.startswith(("shape-", "context-")):
                self.assertEqual(row["constrained_equal"], 0)
            else:
                self.assertEqual(row["fresh"]["false_numbers"], 8)
                self.assertEqual(report["fresh"][key]["pair_exact"], 0)
