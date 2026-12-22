"""Small synthetic controls. Full corpus restores require the opt-in script."""

import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments import restore_probe as probe


class RestoreProbeTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {"a/nodes.json": b"\x00\r\n\xfe", "b/nodes.json": b"abc", "a/empty.json": b""}
        self.root = self.tree()

    def tree(self):
        directory = TemporaryDirectory(prefix="corollary-restore-")
        self.addCleanup(directory.cleanup)
        return Path(directory.name)

    def test_empty_unchanged_and_damaged_match_in_separate_trees(self):
        probe.writer._restore_snapshot(self.snapshot, self.root)
        digest = probe.writer.working_tree_digest(self.root)
        for selective in (False, True):
            with self.subTest(selective=selective):
                result = probe.trial(self.snapshot, digest, selective, "a/nodes.json", "b/nodes.json")
                self.assertEqual(result["empty"]["reads"], 0)
                self.assertEqual(result["empty"]["writes"], 3)
                self.assertEqual(result["empty"]["written_bytes"], 7)
                self.assertEqual(result["unchanged"]["written_bytes"], 0 if selective else 7)
                self.assertEqual(result["unchanged"]["read_bytes"], 7 if selective else 0)
                self.assertEqual(result["damaged"]["read_bytes"], 4 if selective else 0)
                self.assertEqual(result["damaged"]["writes"], 2 if selective else 3)
                self.assertEqual(result["damaged"]["written_bytes"], 7)
        self.assertEqual(probe.writer._corpus_snapshot(self.root), self.snapshot)

    def test_identical_metadata_is_not_identical_content(self):
        probe.writer._restore_snapshot(self.snapshot, self.root)
        digest = probe.writer.working_tree_digest(self.root)
        probe._damage(self.root, "a/nodes.json", "b/nodes.json")
        # A skip-existing control makes the missing file but leaves the edit.
        missing = {k: v for k, v in self.snapshot.items() if not (self.root/k).exists()}
        probe.writer._restore_snapshot(missing, self.root)
        with self.assertRaisesRegex(ValueError, "differs"):
            probe.verify(self.root, self.snapshot, digest)
        row = probe.measure(self.snapshot, self.root, True)
        self.assertEqual(row["writes"], {"a/nodes.json": 4})
        probe.verify(self.root, self.snapshot, digest)
        with self.assertRaisesRegex(ValueError, "differs"):
            probe.verify(self.root, self.snapshot, "wrong digest")

    def test_extra_file_survives_both_helpers_but_fails_verification(self):
        for selective in (False, True):
            root = self.tree()
            probe.writer._restore_snapshot(self.snapshot, root)
            digest = probe.writer.working_tree_digest(root)
            extra = root/"a"/"unexpected.json"
            extra.write_bytes(b"keep me")
            probe.measure(self.snapshot, root, selective)
            self.assertEqual(extra.read_bytes(), b"keep me")
            with self.assertRaisesRegex(ValueError, "differs"):
                probe.verify(root, self.snapshot, digest)

    def test_unsafe_keys_fail_before_any_writer_call(self):
        bad = ("../outside.json", "/root.json", "C:/file.json", "a/../b.json", "a\\escape.json",
               "a/secret:alt.json", "a/NUL.json", "a/NODES.json", "a//x.json")
        with patch.object(probe.writer, "_restore_snapshot") as writer:
            for key in bad:
                for selective in (False, True):
                    snapshot = {**self.snapshot, key: b""}
                    with self.subTest(key=key, selective=selective), self.assertRaises(ValueError):
                        probe.measure(snapshot, self.root, selective)
            writer.assert_not_called()
        self.assertFalse(list(self.root.iterdir()))

    def test_source_tree_is_never_an_eligible_destination(self):
        with (patch.object(probe, "ROOT", self.root),
              patch.object(probe.writer, "_restore_snapshot") as writer):
            for selective in (False, True):
                with self.assertRaisesRegex(ValueError, "disposable"):
                    probe.measure(self.snapshot, self.root, selective)
            writer.assert_not_called()

    def test_hard_link_to_another_tree_is_refused_even_when_identical(self):
        other = self.tree()/"source"
        other.write_bytes(self.snapshot["a/nodes.json"])
        (self.root/"a").mkdir()
        (self.root/"a/nodes.json").hardlink_to(other)
        for selective in (False, True):
            with self.assertRaisesRegex(ValueError, "private"):
                probe.measure(self.snapshot, self.root, selective)
            self.assertEqual(other.read_bytes(), self.snapshot["a/nodes.json"])
            self.assertFalse((self.root/"b").exists())

    def test_bad_directory_types_including_windows_reparse_points(self):
        for mode in (stat.S_IFLNK, stat.S_IFREG, stat.S_IFDIR):
            attrs = stat.FILE_ATTRIBUTE_REPARSE_POINT if mode == stat.S_IFDIR else 0
            info = SimpleNamespace(st_mode=mode, st_file_attributes=attrs)
            with self.assertRaisesRegex(ValueError, "private"):
                probe._private(info, True)

    def test_read_failure_is_not_treated_as_absence(self):
        (self.root/"a").mkdir()
        target = self.root/"a/nodes.json"
        target.write_bytes(b"bad")
        with patch.object(Path, "read_bytes", side_effect=PermissionError("read denied")):
            with self.assertRaisesRegex(PermissionError, "read denied"):
                probe.measure(self.snapshot, self.root, True)
            self.assertFalse((self.root/"b").exists())
            probe.measure(self.snapshot, self.root, False)
        self.assertEqual(target.read_bytes(), self.snapshot["a/nodes.json"])

    def test_writing_equal_bytes_can_fail_while_skipping_them_succeeds(self):
        probe.writer._restore_snapshot(self.snapshot, self.root)
        with patch.object(Path, "write_bytes", side_effect=PermissionError("write denied")):
            with self.assertRaisesRegex(PermissionError, "write denied"):
                probe.measure(self.snapshot, self.root, False)
            self.assertEqual(probe.measure(self.snapshot, self.root, True)["writes"], {})
            changed = {**self.snapshot, "a/nodes.json": b"changed"}
            with self.assertRaisesRegex(PermissionError, "write denied"):
                probe.measure(changed, self.root, True)

    @unittest.skipUnless(os.name == "nt", "Windows read-only attribute")
    def test_windows_read_only_file_exposes_a_real_failure_difference(self):
        target = self.root/"a/nodes.json"
        probe.writer._restore_snapshot(self.snapshot, self.root)
        target.chmod(stat.S_IREAD)
        try:
            with self.assertRaises(PermissionError):
                probe.measure(self.snapshot, self.root, False)
            self.assertEqual(probe.measure(self.snapshot, self.root, True)["writes"], {})
            for selective in (False, True):
                changed = {**self.snapshot, "a/nodes.json": b"other"}
                with self.assertRaises(PermissionError):
                    probe.measure(changed, self.root, selective)
            self.assertEqual(probe.writer._corpus_snapshot(self.root), self.snapshot)
        finally:
            target.chmod(stat.S_IWRITE)
