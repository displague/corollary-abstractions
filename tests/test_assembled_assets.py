"""Exercise release packaging with tiny files, plus the real committed ledger roster."""

from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZipFile, ZipInfo

from experiments import check_assembled_assets as assets


class AssetCheck(unittest.TestCase):
    def test_real_training_evidence_without_model_files(self):
        roster = assets.expected(assets.prior.RESULTS)
        manifest = {assets.PREFIX+k: v[0] for k, v in roster.items()}
        self.assertEqual(assets.summary(manifest), dict(
            paths=286, distinct_hashes=283, bytes=20069136,
            manifest_sha256="2f8c53ed7c293e1c9269f3d413fc12c19e8d344389cdda254c98e94db942d7f5"))
        rates = {assets.PREFIX+k: v[0] for k, v in assets.expected(assets.prior.RESULTS, rates=True).items()}
        self.assertLess(rates.items(), manifest.items())
        self.assertEqual(assets.summary(rates, rates=True), dict(
            paths=283, distinct_hashes=280, bytes=19879644,
            manifest_sha256="a478bb5bc31fe34d938ea6d86a3c63ca4b3e026fed1462bfa406fd166d7cbdd8"))
        previous = assets.expected(assets.prior.RESULTS, historical=True)
        old = {assets.PREFIX+k: v[0] for k, v in previous.items()}
        self.assertLess(old.items(), rates.items())
        with self.assertRaises(ValueError):
            assets.expected(assets.prior.RESULTS, rates=True, historical=True)
        self.assertEqual(assets.summary(old, historical=True), dict(
            paths=277, distinct_hashes=274, bytes=19068240,
            manifest_sha256="9a741ae5f6397580fce5d31a5b595e5e05f9be61d4d4b735a72ed24e806dc0c9"))
        for seed in (17, 29, 43):
            self.assertEqual(roster[f"observations/unlinked-{seed}.pt"],
                             roster[f"observations-controlled/unlinked-{seed}.pt"])
            self.assertNotEqual(roster[f"observations/linked-{seed}.pt"],
                                roster[f"observations-controlled/linked-{seed}.pt"])
        with patch.object(assets, "RECEIPTS", "0"*64), self.assertRaises(ValueError):
            assets.expected(assets.prior.RESULTS)

    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root/"group/one.pt"
        self.path.parent.mkdir()
        self.path.write_bytes(b"one")
        self.zip = self.root/"candidate.zip"
        self.ledger = {"group/one.pt": (sha256(b"one").hexdigest(), 3)}

    def small(self):
        for item in (patch.object(assets, "expected", return_value=self.ledger),
                     patch.object(assets, "SIZE", 3)):
            item.start()
            self.addCleanup(item.stop)

    def test_verified_archive_does_not_need_installed_weights(self):
        self.small()
        result = assets.build(self.root, self.zip)
        before = self.zip.read_bytes()
        with self.assertRaises(FileExistsError):
            assets.build(self.root, self.zip)
        other = self.root/"another.zip"
        assets.build(self.root, other)
        self.assertEqual(before, other.read_bytes())
        self.path.unlink()
        self.assertEqual(assets.check_zip(self.root, self.zip), result)

    def test_corrupt_extra_missing_and_linked_weights(self):
        self.small()
        assets.verify(self.root)
        self.path.write_bytes(b"two")
        with self.assertRaises(ValueError):
            assets.verify(self.root)
        self.path.write_bytes(b"one")
        extra = self.path.with_name("extra.PT")
        extra.write_bytes(b"two")
        with self.assertRaises(ValueError):
            assets.verify(self.root)
        extra.unlink()
        self.path.unlink()
        with self.assertRaises(ValueError):
            assets.verify(self.root)
        self.path.write_bytes(b"one")
        try:
            (self.root/"alias").hardlink_to(self.path)
        except OSError:
            self.skipTest("Hard links unavailable")
        with self.assertRaises(ValueError):
            assets.verify(self.root)

    def test_archive_does_not_accept_a_truncated_name(self):
        self.small()
        path = assets.PREFIX+"group/one.pt"
        with ZipFile(self.zip, "w") as archive:
            member = ZipInfo(path+"-x")
            member.create_system = 3
            member.external_attr = 0o100644 << 16
            archive.writestr(member, b"one")
        raw = self.zip.read_bytes()
        encoded = path.encode()
        self.assertEqual(raw.count(encoded+b"-x"), 2)
        self.zip.write_bytes(raw.replace(encoded+b"-x", encoded+b"\x00x"))
        with self.assertRaises(ValueError):
            assets.check_zip(self.root, self.zip)

    def test_archive_members_must_be_unique_regular_and_exact(self):
        self.small()
        name = assets.PREFIX+"group/one.pt"
        row = (name, b"one", 0o100644)
        for rows in ([], [row, row], [row, ("extra.pt", b"", 0o100644)],
                     [(name, b"one", 0o120777)], [(name, b"two", 0o100644)],
                     [(name, b"long", 0o100644)], [("../one.pt", b"one", 0o100644)]):
            with self.subTest(rows=rows), warnings.catch_warnings():
                warnings.filterwarnings("ignore", message="Duplicate name:")
                with ZipFile(self.zip, "w") as archive:
                    for path, data, mode in rows:
                        member = ZipInfo(path)
                        member.create_system = 3
                        member.external_attr = mode << 16
                        archive.writestr(member, data)
                with self.assertRaises(ValueError):
                    assets.check_zip(self.root, self.zip)
