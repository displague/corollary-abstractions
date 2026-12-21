"""Check the committed aggregate offline and use only invented prompts in fixtures."""
import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments import word_problem_coverage as coverage


class ReportTests(unittest.TestCase):
    def test_manifest_and_totals(self):
        evidence = json.loads(coverage.REPORT.read_bytes())
        manifest = json.loads((coverage.SOURCES / "manifest.json").read_bytes())
        pins = {s["id"]: s for s in manifest["sources"]}
        self.assertEqual(evidence["heuristics"], coverage.CUES)
        groups = {name: list(keys) for name, keys in coverage.COMBINATIONS.items()}
        self.assertEqual(evidence["all_required"], groups)
        for source in (coverage.GOEDEL, coverage.GSM):
            record = evidence[source]
            self.assertEqual(record["revision"], pins[source]["hf_revision"])
            self.assertEqual(record["rows"], sum(f["row_count"] for f in pins[source]["files"]))
            self.assertEqual(record["rows"], record["unique_nonblank"] +
                             record["repeated_nonblank_rows"] + record["blank_or_null"])
            self.assertLessEqual(evidence["shared_unique_texts"], record["unique_nonblank"])
            for key in ("by_row", "by_unique_text"):
                values = record[key]
                self.assertEqual(set(values), set(coverage.CUES) | set(groups))
                for group, members in groups.items():
                    self.assertLessEqual(values[group], min(values[m] for m in members))
            for cue, count in record["by_unique_text"].items():
                self.assertLessEqual(count, record["by_row"][cue])
                self.assertLessEqual(count, record["unique_nonblank"])


@unittest.skipUnless(importlib.util.find_spec("pyarrow"), "Parquet fixture needs PyArrow")
class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def source(self, key, *shards):
        import pyarrow as pa
        import pyarrow.parquet as pq

        paths = []
        pins = []
        for number, columns in enumerate(shards):
            path = self.root / f"{number}.parquet"
            data = pa.table(columns)
            pq.write_table(data, path)
            paths.append(path)
            pins.append(dict(size_bytes=path.stat().st_size, row_count=len(data),
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        return dict(id=key, hf_revision="fixture", files=pins), paths

    def test_shard_overlap_blank_ids_and_combined_cues(self):
        prompt = "Actually, half a mile each day for four days."
        source, paths = self.source(
            coverage.GOEDEL,
            dict(problem_id=["a", "b", "c"], informal_statement=[prompt, None, " "]),
            dict(problem_id=["d", "e"], informal_statement=[prompt, prompt.upper()]),
        )
        stats, digests = coverage.audit(source, paths, {"a", "b", "d", "missing"})
        self.assertEqual(stats["rows"], 5)
        self.assertEqual(stats["blank_or_null"], 2)
        self.assertEqual(stats["derived_ids_with_nonblank_text"], 2)
        self.assertEqual(stats["repeated_nonblank_rows"], 1)
        self.assertEqual(stats["by_row"]["rate_duration_half"], 3)
        self.assertEqual(stats["by_unique_text"]["rate_duration_correction"], 2)
        self.assertNotIn(prompt, json.dumps(stats))
        gsm, files = self.source(coverage.GSM, dict(question=[prompt, "A week?"], answer=["", prompt]))
        other, questions = coverage.audit(gsm, files)
        self.assertEqual(len(digests & questions), 1)
        self.assertEqual(other["by_row"]["mile_and_day"], 1)

    def test_bad_digest_and_row_count_are_rejected(self):
        source, paths = self.source(coverage.GSM, dict(question=["One cat."]))
        source["files"][0]["row_count"] = 2
        with self.assertRaisesRegex(ValueError, "Row count"):
            coverage.audit(source, paths)
        source["files"][0]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            coverage.audit(source, paths)
