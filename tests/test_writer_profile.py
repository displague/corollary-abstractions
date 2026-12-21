"""Small non-timing controls for the standalone WRITE measurement."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import writer_profile as profile


def corpus(root, name, template):
    path = root / name / "nodes.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps({"statement_nodes": [
        {"statement_id": name, "structural_signature": {"anonymized_template": template}}
    ]}), encoding="utf-8")
    return path


class WriterProfileTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stats = {"parsed": 0, "reused": 0}
        self.load = profile.paired_loader(self.stats)

    def check(self):
        full = profile.matcher.load_nodes(self.root)
        actual = self.load(self.root)
        self.assertEqual(actual, full)
        self.assertEqual(profile.matcher.build_report(*actual), profile.matcher.build_report(*full))
        return actual

    def test_edited_removed_added_and_unchanged(self):
        corpus(self.root, "changed", "P = Q")
        deleted = corpus(self.root, "deleted", "A = B")
        corpus(self.root, "same", "Q = P")
        corpus(self.root, "missing", "")
        before, issues = self.check()
        self.assertTrue(issues)
        corpus(self.root, "changed", "P = P")  # same path and length
        deleted.unlink()
        corpus(self.root, "new", "Q = P")
        after, new_issues = self.check()
        self.assertEqual(issues, new_issues)
        self.assertNotEqual(before[0].shape, after[0].shape)
        self.assertEqual([n.discipline for n in after], ["changed", "new", "same"])
        self.assertEqual(self.stats, {"parsed": 6, "reused": 2})
        with self.assertRaises(ValueError):
            self.load(self.root)

    def test_matching_bytes_at_new_path_change_fallback_discipline(self):
        initial = corpus(self.root, "a", "P = Q")
        self.check()
        initial.parent.rename(self.root / "b")
        nodes, _ = self.check()
        self.assertEqual(nodes[0].discipline, "b")
        self.assertEqual(self.stats, {"parsed": 2, "reused": 0})

    def test_corruption_does_not_reuse_prior_answer(self):
        path = corpus(self.root, "a", "P = Q")
        self.check()
        path.write_text("{", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.load(self.root)

    def test_new_delta_is_cold(self):
        corpus(self.root, "a", "P = Q")
        self.check()
        stats = {"parsed": 0, "reused": 0}
        profile.paired_loader(stats)(self.root)
        self.assertEqual(stats, {"parsed": 1, "reused": 0})


class CombinedProfileTests(unittest.TestCase):
    def test_restores_search_if_measurement_fails(self):
        original = profile.matcher.shape_resort

        def fail(shadow):
            self.assertTrue(shadow)
            self.assertIsNot(profile.matcher.shape_resort, original)
            raise RuntimeError("interrupted test")

        with patch.object(profile, "measure", fail):
            with self.assertRaisesRegex(RuntimeError, "interrupted test"):
                profile.combined()
        self.assertIs(profile.matcher.shape_resort, original)

    def test_rejects_different_saved_receipt_without_rerunning_baseline(self):
        original = profile.matcher.shape_resort
        with patch.object(profile, "measure", return_value=({}, b"wrong")) as run:
            with self.assertRaisesRegex(ValueError, "combined receipt differs"):
                profile.combined()
            run.assert_called_once_with(True)
        self.assertIs(profile.matcher.shape_resort, original)
