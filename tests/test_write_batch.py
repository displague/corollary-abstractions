"""Small controls for the opt-in WRITE worker. No real staging here."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from experiments import write_batch as batch
from tests.test_writer_profile import corpus


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parser = batch.WorkerParser()

    def check(self):
        got = self.parser.load(self.root)
        expected = batch.profile.matcher.load_nodes(self.root)
        self.assertEqual(got, expected)
        for_report = batch.profile.matcher.build_report
        self.assertEqual(for_report(*got), for_report(*expected))
        return got

    def test_edit_despite_same_path_length_and_time_then_drop_and_recreate(self):
        path = corpus(self.root, "a", "P = Q")
        stamp = path.stat()
        self.check()
        corpus(self.root, "a", "P = P")
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertEqual(path.stat().st_size, stamp.st_size)
        self.check()
        path.unlink()
        self.check()
        corpus(self.root, "a", "P = P")
        self.check()
        path.parent.rename(self.root/"b")
        nodes, _ = self.check()
        self.assertEqual(nodes[0].discipline, "b")
        self.assertEqual(self.parser.calls, {"parsed": 4})

    def test_caller_cannot_poison_or_carry_forward_answers(self):
        corpus(self.root, "a", "P = Q")
        corpus(self.root, "b", "")
        nodes, problems = self.check()
        nodes[0].missing_slots.append("poison")
        problems.clear()
        self.check()
        self.assertEqual(self.parser.calls, {"parsed": 2, "reused": 2})
        self.parser = batch.WorkerParser()
        self.check()
        self.assertEqual(self.parser.calls, {"parsed": 2})

    def test_malformed_input_does_not_return_earlier_result(self):
        path = corpus(self.root, "a", "P = Q")
        self.check()
        path.write_text("{", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.parser.load(self.root)

    def test_one_changed_report_or_receipt_aborts_the_comparison(self):
        first = {"evidence": {"reports": ["one", "two"], "receipts": ["accepted"]}, "suite_s": 2}
        other = deepcopy(first)
        other["suite_s"] = 1
        self.assertEqual(batch.compare(first, other)["shared"], {"suite_s": 1})
        for field in first["evidence"]:
            other = deepcopy(first)
            other["evidence"][field][0] = "different"
            with self.assertRaises(ValueError):
                batch.compare(first, other)
