"""Check the three ledger formats without installing checkpoints or importing Torch."""
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import check_reader_assets as assets


class ReaderLedgers(unittest.TestCase):
    def test_committed_ledgers_identify_the_frozen_set(self):
        entries = assets.expected()
        self.assertEqual(len(entries), 21)
        manifest = {"experiments/results/" + name: digest for name, (digest, _) in entries.items()}
        self.assertEqual(len(set(manifest.values())), 21)
        self.assertEqual(sha256(assets.payload(manifest)).hexdigest(),
                         "a4b1ef0d7641781c686d80363fb94b5a005f5647a6597fafe2e7736c4487014b")


class ReaderAssets(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.groups = list(assets.GROUPS)
        groups = patch.object(assets, "GROUPS", self.groups)
        groups.start()
        self.addCleanup(groups.stop)
        self.manifest = {}
        for i, (folder, _, field, suffix, arms, _) in enumerate(self.groups):
            directory = self.root / folder
            directory.mkdir()
            rows = {}
            for arm in arms.split():
                for seed in (11, 23, 47):
                    key = f"{arm}-{seed}"
                    path = directory / (key + ".pt")
                    name = path.relative_to(self.root).as_posix()
                    data = name.encode()
                    path.write_bytes(data)
                    digest = sha256(data).hexdigest()
                    row = {"sha256": digest}
                    if not suffix:
                        row["bytes"] = len(data)
                    rows[key + suffix] = row
                    self.manifest["experiments/results/" + name] = digest
            self.freeze(i, {field: rows})

    def freeze(self, i, data):
        *spec, _ = self.groups[i]
        text = (json.dumps(data, sort_keys=True) + "\n").encode()
        (self.root / (spec[1]+".json")).write_bytes(text.replace(b"\n", b"\r\n"))
        self.groups[i] = (*spec, sha256(text).hexdigest())

    def test_crlf_ledger_and_lf_manifest(self):
        files = assets.verify(self.root)
        self.assertEqual(files, self.manifest)
        self.assertEqual(list(files), sorted(files))
        data = assets.payload(files)
        self.assertNotIn(b"\r", data)
        self.assertEqual(data.count(b"\n"), 21)
        self.assertTrue(data.endswith(b"\n"))

    def test_same_size_corruption_and_missing_fit(self):
        path = self.root / "choice-readers/words-11.pt"
        path.write_bytes(b"x"*path.stat().st_size)
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            assets.verify(self.root)
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            assets.verify(self.root)

    def test_bad_size_and_extra_nested_checkpoint(self):
        folder = self.root / "inventory-properties"
        extra = folder / "nested/stray.PT"
        extra.parent.mkdir()
        extra.write_bytes(b"unexpected")
        with self.assertRaisesRegex(ValueError, "extra"):
            assets.verify(self.root)
        extra.unlink()
        (folder / "words-11.pt").write_bytes(b"x")
        with self.assertRaisesRegex(ValueError, "byte count mismatch"):
            assets.verify(self.root)

    def test_ledger_pin_and_roster_are_separate_checks(self):
        path = self.root / "choice_training.json"
        ledger = json.loads(path.read_bytes())
        rows = ledger["checkpoints"]
        rows["shape-11"] = rows.pop("shape-11.pt")
        path.write_text(json.dumps(ledger), encoding="utf8")
        with self.assertRaisesRegex(ValueError, "Changed ledger"):
            assets.verify(self.root)
        self.freeze(0, ledger)
        with self.assertRaisesRegex(ValueError, "roster"):
            assets.verify(self.root)

    def test_duplicate_digest_across_directories(self):
        ledger = json.loads((self.root / "address_programs.json").read_bytes())
        ledger["weights"]["zero-23"]["sha256"] = self.manifest[
            "experiments/results/choice-readers/shape-23.pt"]
        self.freeze(1, ledger)
        with self.assertRaisesRegex(ValueError, "duplicate checkpoint"):
            assets.verify(self.root)

    def test_ledger_directory_and_checkpoint_links_are_rejected(self):
        # Exercise the link checks even on Windows without symlink privileges.
        for name in ("", "inventory_property_training.json", "address-programs",
                     "choice-readers/shape-47.pt"):
            target = self.root / name
            with self.subTest(name=name), patch.object(Path, "is_symlink", lambda p: p == target):
                with self.assertRaises(ValueError):
                    assets.verify(self.root)

    def test_hard_link_to_valid_checkpoint_is_rejected(self):
        (self.root / "second_name").hardlink_to(self.root / "choice-readers/words-11.pt")
        with self.assertRaisesRegex(ValueError, "unlinked"):
            assets.verify(self.root)
