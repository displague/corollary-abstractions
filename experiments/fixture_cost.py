"""Probe one real WRITE test with eager and first-access fixtures. Run standalone."""

from __future__ import annotations

import json
from pathlib import Path
import shutil
from statistics import median
import sys
from time import perf_counter
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import test_write_stage as stage  # noqa: E402

METHOD = "test_receipt_writer_retries_partial_os_writes"
TREES = ("scripts", "data", "prover", "schema")


class Lazy(stage.AcceptedCandidateTests):
    """Retain the original method and both inherited class digest checks."""

    def setUp(self):
        self._repo = None

    @property
    def repo(self):
        if self._repo is None:
            self._repo = stage.MiniRepo()
            self.addCleanup(self._repo.close)
        return self._repo

    def test_forced_copy(self):
        relative = Path("schema/equation-node.schema.json")
        source = ROOT / relative
        before = source.read_bytes()
        sandbox = self.repo.root
        temporary = Path(self.repo._temporary.name).resolve(strict=True)
        target = sandbox / relative
        self.assertEqual(target.resolve(strict=True), temporary / "repo" / relative)
        self.assertFalse(target.samefile(source))
        self.assertEqual(target.stat().st_nlink, 1)
        self.assertEqual(target.read_bytes(), before)
        target.write_bytes(b"private mutation")
        self.assertEqual(target.read_bytes(), b"private mutation")
        self.assertEqual(source.read_bytes(), before)


def measure(cls, method):
    """Count successful MiniRepo copies, including Windows native copy2 calls."""
    counts = {tree: {"files": 0, "bytes": 0} for tree in TREES}

    def copytree(src, dst, **kwargs):
        if Path(src).parent != ROOT:
            raise ValueError("unexpected fixture source")
        row = counts[Path(src).name]

        def copy_file(source, destination):
            result = shutil.copy2(source, destination)
            size = Path(result).stat()
            if size.st_nlink != 1 or Path(result).is_symlink():
                raise RuntimeError("fixture copy is shared")
            row["files"] += 1
            row["bytes"] += size.st_size
            return result

        return shutil.copytree(src, dst, copy_function=copy_file, **kwargs)

    result = unittest.TestResult()
    suite = unittest.TestSuite([cls(method)])
    # Only redirect the test module's top-level calls. copytree itself recurses
    # normally, carrying the counting copy function and the original ignores.
    with patch.object(stage, "shutil", wraps=shutil) as files, patch.object(
            stage, "working_tree_digest", wraps=stage.working_tree_digest) as digest:
        files.copytree.side_effect = copytree
        start = perf_counter()
        suite.run(result)
        elapsed = perf_counter() - start
        if (result.testsRun != 1 or result.skipped or not result.wasSuccessful()
                or result.expectedFailures):
            raise RuntimeError((result.errors, result.failures, result.skipped))
        if digest.call_count != 2 or any(args != (ROOT,) for args, _ in digest.call_args_list):
            raise RuntimeError("missing repository integrity checks")
    return {"seconds": round(elapsed, 6), "trees": counts,
            "files": sum(row["files"] for row in counts.values()),
            "bytes": sum(row["bytes"] for row in counts.values())}


def main():
    runs = {"ordinary": [], "lazy": []}
    cases = (("ordinary", stage.AcceptedCandidateTests), ("lazy", Lazy))
    for i in range(3):
        for name, case in (cases if i % 2 == 0 else cases[::-1]):
            runs[name].append(measure(case, METHOD))
    control = measure(Lazy, "test_forced_copy")
    if any(row["files"] == 0 for row in control["trees"].values()):
        raise RuntimeError("forced copy omitted a fixture tree")
    if any(row["trees"] != control["trees"] for row in runs["ordinary"]):
        raise RuntimeError("forced and ordinary copies differ")
    if any(row["files"] for row in runs["lazy"]):
        raise RuntimeError("prediction failed: partial writes required a fixture")
    print(json.dumps({
        "method": METHOD,
        "runs": runs,
        "median_seconds": {key: median(r["seconds"] for r in group)
                           for key, group in runs.items()},
        "forced_private_copy": control,
    }, indent=2))


if __name__ == "__main__":
    main()
