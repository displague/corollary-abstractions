"""Small independent differential tests for the opt-in validation worker."""
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import validation_trial as trial


class ValidationTrialTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="validation-control-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in ("scripts", "schema"):
            shutil.copytree(trial.ROOT / name, self.root / name,
                            ignore=shutil.ignore_patterns(*trial.writer.SCRATCH_IGNORED))
        self.path = self.root / "data/algebra/nodes.json"
        self.path.parent.mkdir(parents=True)
        self.original = (trial.ROOT / "data/algebra/nodes.json").read_bytes()
        self.path.write_bytes(self.original)
        self.worker = trial.Worker(True)

    def reference(self):
        return trial.cold(self.root, self.root / "data", self.root / trial.SCHEMA, self.root)[0]

    def check(self, code, hits, needle=None):
        reference = self.reference()
        result, sample = self.worker.run(self.root)
        self.assertEqual(result, reference)
        self.assertEqual(result.returncode, code, result)
        if hits is None:
            self.assertIn("fallback", sample)
        else:
            self.assertNotIn("fallback", sample)
            self.assertEqual(sample["calls"].get("hits", 0), hits)
            for _, name in trial.GLOBAL_CHECKS:
                self.assertEqual(sample["calls"][name], 1)
        if needle:
            self.assertIn(needle, result.stdout + result.stderr)
        return result

    def invalidate(self):
        raw = self.original.replace(b'"epistemic_status": "formal"', b'"epistemic_status": "forged"', 1)
        self.assertEqual(len(raw), len(self.original))
        stat = self.path.stat()
        self.path.write_bytes(raw)
        os.utime(self.path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertEqual(self.path.stat().st_mtime_ns, stat.st_mtime_ns)
        return raw

    def test_same_metadata_edit_and_real_content_blind_control(self):
        self.check(0, 0)
        self.check(0, 1)
        key = "algebra/nodes.json"
        old = self.worker.previous[key]
        raw = self.invalidate()
        self.check(1, 0, "invalid epistemic_status `forged`")
        self.check(1, 1)
        # Simulate a defective content-blind cache that believes old results
        # correspond to the current file even though the stat has not changed.
        self.worker.previous[key] = replace(old, raw=raw)
        wrong, _ = self.worker.run(self.root)
        self.assertEqual(wrong.returncode, 0)
        self.assertEqual(self.reference().returncode, 1)

    def test_global_proof_checks_remain_live_on_all_cache_hits(self):
        self.check(0, 0)
        artifact = self.root / "prover/trace.json"
        artifact.parent.mkdir()
        artifact.write_bytes(b"[]")
        manifest = artifact.parent / "proof-artifact-manifest.json"
        manifest.write_text(json.dumps({"artifacts": {"prover/trace.json": {
            "sha256": sha256(artifact.read_bytes()).hexdigest()}}}), encoding="utf-8")
        self.check(0, 1)
        artifact.write_bytes(b"[ ]")
        self.check(1, 1, "manifest pins")
        artifact.write_bytes(b"[]")
        self.check(0, 1)

    def test_schema_and_relative_path_invalidation(self):
        self.check(0, 0)
        schema = self.root / trial.SCHEMA
        original = schema.read_bytes()
        changed = json.loads(original)
        changed["properties"]["title"]["not"] = {"const": "Quadratic Formula"}
        schema.write_text(json.dumps(changed), encoding="utf-8")
        self.check(1, 0, "Quadratic Formula")
        schema.write_bytes(original)
        self.check(0, 0)
        renamed = self.root / "data/renamed/nodes.json"
        renamed.parent.mkdir()
        self.path.rename(renamed)
        self.check(0, 0)
        self.assertEqual(set(self.worker.previous), {"renamed/nodes.json"})
        renamed.unlink()
        result, sample = self.worker.run(self.root)
        self.assertEqual(result, self.reference())
        self.assertIn("No */nodes.json", result.stdout)
        self.assertNotIn("fallback", sample)
        self.assertFalse(self.worker.previous)

    def test_malformed_and_runtime_or_source_changes_fall_back(self):
        self.check(0, 0)
        self.path.write_bytes(b"{oops")
        self.check(1, None, "JSONDecodeError")
        self.path.write_bytes(self.original)
        self.check(0, 0)
        with patch.object(sys, "get_int_max_str_digits", return_value=1000):
            self.check(0, None)
        self.check(0, 0)
        with patch.dict(trial.jsonschema.Draft202012Validator.VALIDATORS,
                        {"type": lambda *args: iter(())}):
            self.check(0, None)
        self.check(0, 0)
        script = self.root / "scripts/validate_nodes.py"
        original = script.read_bytes()
        script.write_bytes(original + b"\n# change trusted code\n")
        self.check(0, None)
        script.write_bytes(original)
        self.check(0, 0)

    def test_writer_adapter_preserves_success_and_real_refusal(self):
        self.worker.verify = True
        scratch = self.root / "scratch"
        shutil.copytree(self.root / "data", scratch / "data")
        args = scratch / "data", self.root, scratch, scratch
        self.assertEqual(self.worker.validate_data(*args), trial.writer._validate_data(*args))
        relative = self.path.relative_to(self.root)
        (scratch / relative).write_bytes(self.original.replace(
            b'"epistemic_status": "formal"', b'"epistemic_status": "forged"', 1))
        with self.assertRaises(trial.writer.Refusal) as original:
            trial.writer._validate_data(*args)
        with self.assertRaises(trial.writer.Refusal) as guarded:
            self.worker.validate_data(*args)
        self.assertEqual((original.exception.check, original.exception.detail),
                         (guarded.exception.check, guarded.exception.detail))
        self.assertEqual(guarded.exception.check, "schema_and_link_validation")
        self.assertEqual([s["status"] for s in self.worker.samples], [0, 1])
        self.assertTrue(all("matched_seconds" in s for s in self.worker.samples))
        # Even a changed prefix which would be dropped from the success detail counts.
        reference, _ = trial.cold(self.root, scratch/"data", self.root/trial.SCHEMA, scratch)
        with patch.object(trial, "cold", return_value=(replace(
                reference, stdout="extra\n" + reference.stdout), {"seconds": 0})):
            with self.assertRaisesRegex(ValueError, "diagnostics"):
                self.worker.validate_data(*args)


if __name__ == "__main__":
    unittest.main()
