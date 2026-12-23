"""Verify source-screen comparisons without reading local archives."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from hashlib import sha256

HERE = Path(__file__).resolve().parents[1]/"experiments"
with patch.object(sys, "path", [str(HERE), *sys.path]):
    import role_sources_trial as sources
    import role_mawps as screen
    import role_score as score
    from fit_role_sources import ARMS, SOURCES, mixture


def read(name):
    return json.loads((HERE/"results"/(name+".json")).read_bytes())


class Sources(unittest.TestCase):
    def test_registry_and_ledgers_agree(self):
        registry = json.loads((HERE.parent/"data_sources"/"manifest.json").read_bytes())
        self.assertEqual({r["filename"].removeprefix("role-source/"): r["sha256"]
                          for r in registry["sources"] if r["group"] == "role-source"}, screen.PINS)
        for name, (pin, arms) in sources.PINS.items():
            raw = (HERE/"results"/f"roles_{name}.json").read_bytes()
            self.assertEqual(sha256(raw.replace(b"\r\n", b"\n")).hexdigest(), pin)
            ledger = json.loads(raw)
            self.assertEqual(ARMS[name], arms)
            self.assertEqual(len(ledger["weights"]), 3*len(arms))
            self.assertEqual(ledger["training"]["extra"]["train_sha256"], SOURCES[name])
            self.assertEqual(ledger["training"]["total"], 7204)
            self.assertEqual(ledger["training"]["extra"]["source_sha256"], screen.PINS)

    def test_new_cohort_does_not_share_a_label_with_a_silent_model(self):
        def missing(_):
            return "missing", None
        contrast = score.fresh(missing, second=True)
        self.assertEqual(contrast["pairs"], 0)
        self.assertEqual(contrast["right"], 8)
        self.assertEqual(contrast["numeric"]["wrong"], 72)
        self.assertEqual(contrast["controls"]["right"], 8)
        with self.assertRaises(ValueError):
            score._check(("missing", (0, 0, 1)), (4, 5), 9, (0, 0, 1))

    def test_matched_size_and_duplicate_conflict(self):
        row = ("Han has 3. I have 4. Total?", (0, 0, 1))
        result = mixture([row]*7204, [("Lea has 4. Mo has 2. Sum?", row[1])])
        self.assertEqual(result.count(row), 3604)
        self.assertEqual(len(result), 7204)
        with self.assertRaises(ValueError):
            mixture([row]*7204, [(row[0], None)])

    def test_kept_all_questions_and_every_session(self):
        for evidence in read("role_sources_audit").values():
            self.assertEqual(evidence["direct"], 0)
            self.assertEqual(evidence["retained"], 7204)
        panel = read("role_sources")["methods"]
        self.assertEqual(len(panel), 24)
        for name, record in panel.items():
            self.assertEqual(record["replication"]["total"], 80)
            if not name.startswith("original-"):
                self.assertEqual(record["public"]["total"], 1000)
        prior, now = read("role_session"), read("role_sources_session")
        self.assertEqual(prior["overall"]["default"]["outputs_sha256"],
                         now["overall"]["default"]["outputs_sha256"])
        self.assertEqual(now["scripts"]["total"], 16)
        self.assertEqual(now["overall"]["total"], 1750)
