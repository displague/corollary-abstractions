"""Run from a clean historical checkout with a path to this newer driver."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

TIP = "c6c4e21273bc64ccd63d10b031e4b068eaac4d96"
EXPECTED = "921ce5b0ef8afcb90247d67d29a82f342696f73c2fd64ca20751eb205c02ff41"


def check(tree):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=tree).strip()
    if git("rev-parse", "HEAD").decode() != TIP or git("status", "--porcelain"):
        raise ValueError("Need a clean checkout of "+TIP)


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.rows = []

    def addSuccess(self, test):
        self.rows.append(test.id())


def main():
    tree = Path.cwd().resolve()
    check(tree)
    # The new loader is the only import from the driver tree. Its relative
    # imports (including the original matcher and writer) resolve at TIP.
    sys.path[:1] = [str(tree), str(tree/"tests")]
    driver = Path(__file__).with_name("write_batch.py")
    spec = spec_from_file_location("experiments.write_batch", driver)
    batch = module_from_spec(spec)
    spec.loader.exec_module(batch)
    writer = batch.profile.writer
    if (batch.ROOT != tree or Path(writer.__file__).resolve() != tree/"scripts"/"write_stage.py"
            or Path(batch.profile.matcher.__file__).resolve() != tree/"scripts"/"match_signatures.py"):
        raise ValueError("Wrong imports")
    parser = batch.WorkerParser()
    hooks = SimpleNamespace(load_nodes=parser.load, build_report=batch.profile.matcher.build_report)
    result = Results()
    start, first = perf_counter(), batch.io_bytes()
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_write_stage.py")
    count = suite.countTestCases()
    if count != 103 or sys.modules["test_write_stage"].accept_write is not writer.accept_write:
        raise ValueError("Wrong test selection")
    with patch.object(writer, "match_signatures", hooks):
        suite.run(result)
    seconds, last = perf_counter()-start, batch.io_bytes()
    check(tree)
    if (not result.wasSuccessful() or result.testsRun != count or len(set(result.rows)) != count
            or len(result.rows) != count):
        raise RuntimeError((result.errors, result.failures, result.skipped))
    payload = "".join(name+"\tok\n" for name in result.rows).encode()
    digest = sha256(payload).hexdigest()
    print(json.dumps(dict(tip=TIP, tests=count, sha256=digest, calls=parser.calls,
                          peak_mib=batch.peak_mib(), seconds=round(seconds, 3),
                          read_write_bytes=[b-a for a, b in zip(first, last)] if first else None), indent=2))
    if digest != EXPECTED:
        raise ValueError("Different module projection from v0.26")


if __name__ == "__main__":
    main()
