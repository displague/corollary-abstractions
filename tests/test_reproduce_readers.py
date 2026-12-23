"""Exercise the three frozen ledger formats without a corpus, Torch or model files."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import reproduce_readers as rebuild


class ReaderRefit(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.target = self.root / "results"
        self.target.mkdir()
        self.out = self.root / "scratch"
        self.blobs = {}
        self.reports = {}
        groups = []
        for folder, ledger, field, suffix, arms, _ in rebuild.assets.GROUPS:
            file = ledger + ".json"
            data = json.loads((rebuild.assets.RESULTS / file).read_bytes())
            for name, row in data[field].items():
                key = folder + "/" + name.removesuffix(".pt") + ".pt"
                blob = self.blobs[key] = key.encode()
                row["sha256"] = sha256(blob).hexdigest()
                if "bytes" in row:
                    row["bytes"] = len(blob)
            pin = json.dumps(data).encode()
            (self.target / file).write_bytes(pin)
            groups.append((folder, ledger, field, suffix, arms, sha256(pin).hexdigest()))
            if not suffix:
                for row in data[field].values():
                    row["seconds"] += 2
            self.reports[file] = data
        self.enterContext(patch.object(rebuild.assets, "GROUPS", groups))
        self.train = self.enterContext(patch.object(rebuild, "_train", side_effect=self.fit))

    def fit(self, directory):
        directory.mkdir()
        for name, report in self.reports.items():
            (directory / name).write_text(json.dumps(report), encoding="utf8")
        for key, blob in self.blobs.items():
            path = directory / key
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(blob)

    def refit(self, install=True):
        return rebuild.reproduce(self.out, results=self.target, install=install)

    def test_durations_can_vary_and_install_is_opt_in(self):
        summary = self.refit(install=False)
        self.assertEqual((summary["checkpoints"], summary["installed"]), (21, 0))
        self.assertEqual(summary["raw_bytes"], sum(map(len, self.blobs.values())))
        self.assertEqual({p.name for p in self.target.iterdir()}, self.reports.keys())
        with self.assertRaises(FileExistsError):
            self.refit()
        self.train.assert_called_once()

    def test_only_new_checkpoints_are_installed(self):
        name = min(self.blobs)
        path = self.target / name
        path.parent.mkdir()
        path.write_bytes(self.blobs[name])
        before = path.stat().st_mtime_ns
        summary = self.refit()
        self.assertEqual(summary["installed"], 20)
        self.assertEqual(before, path.stat().st_mtime_ns)
        manifest = rebuild.assets.verify(self.target)
        self.assertEqual(summary["manifest_sha256"], sha256(rebuild.assets.payload(manifest)).hexdigest())
        self.out = self.root / "second"
        self.assertEqual(self.refit()["installed"], 0)

    def test_final_conflict_prevents_all_copies(self):
        path = self.target / max(self.blobs)
        path.parent.mkdir()
        path.write_bytes(b"preserve")
        with self.assertRaisesRegex(ValueError, "Changed checkpoint"):
            self.refit()
        self.assertEqual(path.read_bytes(), b"preserve")
        self.assertEqual(list(self.target.rglob("*.pt")), [path])

    def test_unexpected_files_rejected_in_either_set(self):
        path = self.target / "inventory-properties/old.txt"
        path.parent.mkdir()
        path.write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "Unexpected file"):
            self.refit()
        self.out = self.root / "second"
        self.blobs["choice-readers/extra.bin"] = b"extra"
        with self.assertRaisesRegex(ValueError, "Unexpected file"):
            self.refit(install=False)
        self.assertFalse(list(self.target.rglob("*.pt")))

    def test_fresh_bytes_checked_independently_of_reports(self):
        name = max(self.blobs)
        self.blobs[name] = b"x" * len(self.blobs[name])
        with self.assertRaisesRegex(ValueError, "Changed checkpoint"):
            self.refit()
        self.assertFalse(list(self.target.rglob("*.pt")))

    def test_training_provenance_and_source_digests_matter(self):
        self.reports["address_programs.json"]["inputs"]["generated"] += 1
        with self.assertRaisesRegex(ValueError, "Training evidence differs"):
            self.refit()
        self.out = self.root / "second"
        self.reports["choice_training.json"]["sources_sha256"]["learn.py"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Changed training source"):
            self.refit()
        self.assertFalse(list(self.target.rglob("*.pt")))

    def test_scratch_must_be_outside_and_destination_unlinked(self):
        with self.assertRaisesRegex(ValueError, "outside"):
            rebuild.reproduce(rebuild.ROOT / "unwanted", results=self.target)
        with patch.object(Path, "is_symlink", lambda p: p == self.out.parent):
            with self.assertRaisesRegex(ValueError, "Linked path"):
                self.refit()
        self.train.assert_not_called()
        with patch.object(Path, "is_symlink", lambda p: p == self.target / "inventory-properties"):
            with self.assertRaisesRegex(ValueError, "Linked path"):
                self.refit()
        self.assertFalse(list(self.target.rglob("*.pt")))

    def test_existing_hard_link_is_rejected_even_if_bytes_match(self):
        name = max(self.blobs)
        path = self.target / name
        path.parent.mkdir()
        path.write_bytes(self.blobs[name])
        (self.root / "alias").hardlink_to(path)
        with self.assertRaisesRegex(ValueError, "unlinked"):
            self.refit()
        self.assertEqual(list(self.target.rglob("*.pt")), [path])
