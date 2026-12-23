"""Exercise the four role ledgers with tiny files. Never train or download."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments import reproduce_roles as rebuild


class RoleLedgerTests(unittest.TestCase):
    def test_frozen_files_across_all_trial_groups(self):
        expected, _ = rebuild._expected(rebuild.assets.RESULTS, rebuild._groups())
        self.assertEqual(rebuild._summary(expected, 0), dict(
            checkpoints=28, installed=0, raw_bytes=3673812,
            manifest_sha256="b6c4af0eca7cfad3fe3d93f8df25d4e7834c9ce2b4d9d1f13275b9c24e97b372"))

    def test_recipe_interpreters_and_offline_output(self):
        out = Path(self.enterContext(TemporaryDirectory()))
        encoder = out/"encoder.exe"
        # Restoring the whole process environment drops empty Git config
        # values on Windows. Give only this module a synthetic environment.
        environ = {"PYTHONHOME": "another-runtime", "KEEP_EMPTY": ""}
        with (patch.object(rebuild, "os", SimpleNamespace(environ=environ)),
              patch.object(rebuild.shutil, "which", return_value=str(encoder)),
              patch.object(rebuild.subprocess, "run") as run):
            rebuild._train(out, "encoder")
        self.assertEqual(environ, {"PYTHONHOME": "another-runtime", "KEEP_EMPTY": ""})
        self.assertEqual(run.call_count, 3)
        first, sources, vector = run.call_args_list
        self.assertEqual(first.args[0][-3:], [
            "experiments/fit_roles.py", out/"role-readers", out/"role_training.json"])
        self.assertEqual(sources.args[0][-2:], ["experiments/fit_role_sources.py", out/"sources"])
        self.assertEqual(vector.args[0][0], encoder)
        self.assertEqual(vector.args[0][-5:], [
            "-m", "experiments.role_vectors", out/"role-vectors", "--training-python", sys.executable])
        self.assertEqual(Path(vector.kwargs["stdout"].name), out/"vector_role_training.json")
        for call in run.call_args_list:
            self.assertTrue(call.kwargs["check"])
            self.assertNotIn("PYTHONHOME", call.kwargs["env"])
            self.assertEqual(call.kwargs["env"]["KEEP_EMPTY"], "")
            self.assertEqual(call.kwargs["env"]["HF_HUB_OFFLINE"], "1")
            self.assertEqual(call.kwargs["env"]["CUDA_VISIBLE_DEVICES"], "")


class RoleRebuildTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.results = self.root/"results"
        self.results.mkdir()
        self.out = self.root/"scratch"
        self.blobs, self.reports, groups = {}, {}, {}
        for name, (file, _, keys) in rebuild._groups().items():
            info = json.loads((rebuild.assets.RESULTS/file).read_bytes())
            for arm, row in info["weights"].items():
                key = f"{name}/{arm}.pt"
                blob = self.blobs[key] = key.encode()
                row.update(sha256=sha256(blob).hexdigest(), bytes=len(blob))
            raw = (json.dumps(info)+"\n").encode()
            (self.results/file).write_bytes(raw.replace(b"\n", b"\r\n"))
            groups[name] = file, sha256(raw).hexdigest(), keys
            if name == "role-vectors":
                info["load_s"] += 1
            for row in info["weights"].values():
                for field in ("seconds", "features_s", "fit_s"):
                    if field in row:
                        row[field] += 1
            self.reports[name] = info
        self.enterContext(patch.object(rebuild, "_groups", return_value=groups))
        self.train = self.enterContext(patch.object(rebuild, "_train", side_effect=self.fit))

    def fit(self, output, encoder_python):
        for group, report in self.reports.items():
            directory, ledger = {
                "role-readers": ("role-readers", "role_training.json"),
                "roles-third": ("sources/third", "sources/third.json"),
                "roles-half": ("sources/half", "sources/half.json"),
                "role-vectors": ("role-vectors", "vector_role_training.json"),
            }[group]
            (output/directory).mkdir(parents=True)
            (output/ledger).write_text(json.dumps(report), encoding="utf8")
            for key, blob in self.blobs.items():
                folder, name = key.split("/")
                if group == folder:
                    (output/directory/name).write_bytes(blob)

    def refit(self, install=True):
        return rebuild.reproduce(self.out, results=self.results, install=install)

    def test_no_install_by_default_and_no_scratch_reuse(self):
        result = rebuild.reproduce(self.out, results=self.results)
        self.assertEqual(result["installed"], 0)
        self.assertEqual(result["raw_bytes"], sum(map(len, self.blobs.values())))
        self.assertFalse(list(self.results.rglob("*.pt")))
        with self.assertRaises(FileExistsError):
            self.refit()
        self.train.assert_called_once()

    def test_partial_install_and_verification(self):
        name = min(self.blobs)
        path = self.results/name
        path.parent.mkdir()
        path.write_bytes(self.blobs[name])
        before = path.stat().st_mtime_ns
        result = self.refit()
        self.assertEqual(result["installed"], 27)
        self.assertEqual(path.stat().st_mtime_ns, before)
        self.assertEqual(rebuild.verify(self.results), dict(result, installed=0))
        self.out = self.root/"second"
        self.assertEqual(self.refit()["installed"], 0)

    def test_last_conflict_does_not_write_earlier_files(self):
        path = self.results/max(self.blobs)
        path.parent.mkdir()
        path.write_bytes(b"mine")
        with self.assertRaisesRegex(ValueError, "Changed checkpoint"):
            self.refit()
        self.train.assert_not_called()
        self.assertEqual(path.read_bytes(), b"mine")
        self.assertEqual(list(self.results.rglob("*.pt")), [path])

    def test_frozen_ledger_and_generated_provenance(self):
        file = self.results/"roles_half.json"
        original = file.read_bytes()
        file.write_bytes(original+b" ")
        with self.assertRaisesRegex(ValueError, "Changed ledger"):
            self.refit()
        self.train.assert_not_called()
        file.write_bytes(original)
        self.reports["role-vectors"]["encoder"]["revision"] = "changed"
        with self.assertRaisesRegex(ValueError, "Training evidence"):
            self.refit()
        self.assertFalse(list(self.results.rglob("*.pt")))

    def test_generated_timing_must_still_be_finite(self):
        self.reports["role-vectors"]["weights"]["lexical"]["features_s"] = float("nan")
        with self.assertRaisesRegex(ValueError, "Invalid time"):
            self.refit()

    def test_generated_file_set_and_bytes_checked(self):
        name = "roles-third/linked-11.pt"
        blob = self.blobs.pop(name)
        with self.assertRaisesRegex(ValueError, "Missing checkpoints"):
            self.refit()
        self.out = self.root/"second"
        self.blobs[name] = b"x"*len(blob)
        with self.assertRaisesRegex(ValueError, "Changed checkpoint"):
            self.refit()
        self.out = self.root/"third"
        self.blobs[name] = blob
        self.blobs["role-vectors/extra.txt"] = b"extra"
        with self.assertRaisesRegex(ValueError, "Unexpected file"):
            self.refit()
        self.assertFalse(list(self.results.rglob("*.pt")))

    def test_reject_checkout_links_and_hard_links(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            rebuild.reproduce(rebuild.ROOT/"invalid", results=self.results)
        with patch.object(Path, "is_symlink", lambda p: p == self.results/"roles-half"):
            with self.assertRaisesRegex(ValueError, "Linked path"):
                self.refit()
        name = min(self.blobs)
        path = self.results/name
        path.parent.mkdir()
        path.write_bytes(self.blobs[name])
        (self.root/"alias").hardlink_to(path)
        with self.assertRaisesRegex(ValueError, "unlinked"):
            self.refit()
        self.train.assert_not_called()
