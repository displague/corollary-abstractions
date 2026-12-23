"""Differential controls on complete snapshots, independent of real WRITE runs."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments.fixture_reuse import MATCH, WholeWorker
from tests.test_writer_profile import corpus


class FixtureReuseTests(unittest.TestCase):
    def setUp(self):
        scratch = TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name) / "first"
        self.other = Path(scratch.name) / "second"
        self.root.mkdir()
        self.other.mkdir()
        self.worker = WholeWorker()

    def check(self, directory=None):
        directory = directory or self.root
        fresh = MATCH.load_nodes(directory)
        actual = self.worker.load(directory)
        self.assertEqual(fresh, actual)
        self.assertEqual(MATCH.build_report(*fresh), MATCH.build_report(*actual))
        return actual

    def test_distinct_fixture_paths_reuse_but_return_private_mutable_nodes(self):
        for root in (self.root, self.other):
            corpus(root, "first", "P = Q")
            corpus(root, "second", "")
        nodes, problems = self.check()
        nodes[0].missing_slots.append("poison")
        problems.clear()
        expected, problems = self.check(self.other)
        self.assertTrue(problems)
        self.assertNotEqual(nodes, expected)
        self.assertEqual(self.worker.whole_calls, {"miss": 1, "hit": 1})
        self.check()
        self.assertEqual(self.worker.whole_calls, {"miss": 1, "hit": 2})

    def test_changed_text_same_metadata_and_names_refute_unconditional_reuse(self):
        path = corpus(self.root, "a", "P = Q")
        stat = path.stat()
        old = self.check()
        corpus(self.root, "a", "P = P")
        os.utime(path, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertEqual(stat.st_size, path.stat().st_size)
        latest = self.check()
        self.assertNotEqual(old[0][0].shape, latest[0][0].shape)
        # Negative control: a whole-load key ignoring content would return old.
        self.assertNotEqual(MATCH.build_report(*old), MATCH.build_report(*latest))
        path.parent.rename(self.root / "b")
        nodes, _ = self.check()
        self.assertEqual(nodes[0].discipline, "b")
        (self.root / "b" / "nodes.json").unlink()
        self.assertEqual(self.check(), ([], []))
        corpus(self.root, "b", "P = P")
        self.check()
        self.check()
        self.assertEqual(self.worker.whole_calls, {"miss": 5, "hit": 1})
        self.assertEqual(len(self.worker.whole), 2)

    def test_mutable_settings_invalidate_both_versions_and_restore(self):
        corpus(self.root, "early", "BEFORE(P, Q) = R")
        corpus(self.root, "late", "LT(P, Q) = R")
        original = self.check()
        self.check()
        with patch.dict(MATCH.HEAD_ALIASES, {"BEFORE": "ordered_compose"}):
            changed = self.check()
            self.assertNotEqual(original, changed)
            self.check()
        self.assertEqual(self.check(), original)
        with patch.object(MATCH, "SHAPE_ARRANGEMENT_BUDGET", 1):
            self.check()
        self.check()
        self.assertEqual(self.worker.whole_calls, {"miss": 5, "hit": 2})

    def test_changed_binding_and_runtime_bypass_and_discard_cache(self):
        corpus(self.root, "case", "P = Q")
        old = self.check()
        def refuse(_):
            raise MATCH.TemplateParseError("deliberate refusal")
        with patch.object(MATCH.Parser, "parse", refuse):
            nodes, problems = self.check()
            self.assertEqual(nodes, [])
            self.assertIn("deliberate refusal", problems[0])
        self.assertEqual(self.check(), old)
        limit = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(limit + 1)
            self.check()
        finally:
            sys.setrecursionlimit(limit)
        self.assertEqual(self.check(), old)
        self.assertEqual(self.worker.whole_calls, {"miss": 3, "fallback": 2})

    def test_corruption_preserves_error_and_never_returns_warm_snapshot(self):
        path = corpus(self.root, "case", "P = Q")
        old = self.check()
        for invalid, error in ((b"{", json.JSONDecodeError), (b"\xff", UnicodeDecodeError)):
            path.write_bytes(invalid)
            with self.assertRaises(error) as ordinary:
                MATCH.load_nodes(self.root)
            with self.assertRaises(error) as reused:
                self.worker.load(self.root)
            self.assertEqual(str(ordinary.exception), str(reused.exception))
            self.assertFalse(self.worker.whole)
            corpus(self.root, "case", "P = Q")
            self.assertEqual(self.check(), old)
        # Eager capture must not change which of two corruptions wins.
        corpus(self.root, "later", "A = B").write_bytes(b"\xff")
        path.write_bytes(b"{")
        with self.assertRaises(json.JSONDecodeError):
            self.worker.load(self.root)
        self.assertFalse(self.worker.whole)
        self.assertEqual(self.worker.whole_calls, {"miss": 4, "read fallback": 2})
