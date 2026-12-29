"""The parallel checker reuses only what it may, and never hides a failure."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
READS = '''import pathlib, unittest
class Reads(unittest.TestCase):
    def test_one(self):
        self.assertEqual(pathlib.Path("told.txt").read_text().strip(), "yes")
'''
STARTS = '''import subprocess, sys, unittest
class Starts(unittest.TestCase):
    def test_child(self):
        self.assertEqual(subprocess.run([sys.executable, "-c", "pass"]).returncode, 0)
'''
SKIPS = '''import unittest
class Whole(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raise unittest.SkipTest("not here")
    def test_a(self): pass
    def test_b(self): pass
'''


class Check(unittest.TestCase):
    def setUp(self):
        self.place = Path(tempfile.mkdtemp(prefix="check-test-"))
        self.addCleanup(shutil.rmtree, self.place, True)
        (self.place / "tests").mkdir()
        shutil.copy(ROOT / "tests/check.py", self.place / "tests/check.py")
        for name, text in (("reads", READS), ("starts", STARTS), ("skips", SKIPS)):
            (self.place / f"tests/test_{name}.py").write_text(text, encoding="utf-8")
        (self.place / "told.txt").write_text("yes\n", encoding="utf-8")
        (self.place / "other.txt").write_text("a\n", encoding="utf-8")
        self.git("init", "-q")
        self.commit()

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid", *args],
                       cwd=self.place, env=env, check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def check(self):
        out = self.place / ".git/summary.json"
        done = subprocess.run([sys.executable, "tests/check.py", "--no-memo", "--workers", "2", "--write", str(out)],
                              cwd=self.place, capture_output=True, encoding="utf-8")
        summary = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(done.returncode == 0, summary["ok"], done.stdout + done.stderr)
        return summary

    def test_reuse_follows_the_files_a_test_read(self):
        first = self.check()
        self.assertTrue(first["ok"])
        self.assertEqual((first["ran"], first["never_started"], first["reused"]), (2, 2, 0))
        self.assertEqual(self.check()["reused"], 3)
        # Only the part that starts a program depends on an unrelated file.
        (self.place / "other.txt").write_text("b\n", encoding="utf-8")
        self.commit()
        self.assertEqual(self.check()["reused"], 2)
        # A change that breaks a test is caught, and the miss is run again.
        (self.place / "told.txt").write_text("no\n", encoding="utf-8")
        self.commit()
        for _ in range(2):
            broken = self.check()
            self.assertFalse(broken["ok"])
            self.assertEqual(broken["failed"], ["test_reads"])
        (self.place / "told.txt").write_text("yes\n", encoding="utf-8")
        self.commit()
        self.assertTrue(self.check()["ok"])

    def test_a_new_file_drops_every_reuse(self):
        self.check()
        (self.place / "new.txt").write_text("a\n", encoding="utf-8")
        self.commit()
        self.assertEqual(self.check()["reused"], 0)


if __name__ == "__main__":
    unittest.main()
