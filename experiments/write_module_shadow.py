"""Replay the original WRITE worker or --settings from its pinned checkout."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter, process_time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

TIP = "c6c4e21273bc64ccd63d10b031e4b068eaac4d96"
SETTINGS_TIP = "af95758cddb836f1e73bc69d7d61af9f08523c2f"
EXPECTED = "921ce5b0ef8afcb90247d67d29a82f342696f73c2fd64ca20751eb205c02ff41"


def check(tree, tip=TIP):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=tree).strip()
    if git("rev-parse", "HEAD").decode() != tip or git("status", "--porcelain"):
        raise ValueError("Need a clean checkout of "+tip)


class Results(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.rows = []

    def addSuccess(self, test):
        self.rows.append(test.id())


class SettingsHooks:
    def __init__(self, batch):
        self.parser = batch.GuardedWorker()
        self.report = batch.profile.matcher.build_report
        self.loads = self.reports = 0

    def load_nodes(self, directory):
        result = self.parser.load(directory)
        self.loads += 1
        return result

    def build_report(self, nodes, problems):
        result = self.report(nodes, problems)
        self.reports += 1
        return result

    def verify(self):
        calls = self.parser.calls
        if (not self.loads or self.loads % 2 or self.loads != self.reports
                or not calls["parsed"] or not calls["reused"] or calls["fallback_loads"]):
            raise ValueError(("Unexpected matcher activity", self.loads, self.reports, calls))


def main():
    if sys.argv[1:] not in ([], ["--settings"]):
        raise SystemExit("usage: write_module_shadow.py [--settings]")
    settings = bool(sys.argv[1:])
    tip = SETTINGS_TIP if settings else TIP
    tree = Path.cwd().resolve()
    check(tree, tip)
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
    if settings:
        hooks = SettingsHooks(batch)
        parser = hooks.parser
    else:
        parser = batch.WorkerParser()
        hooks = SimpleNamespace(load_nodes=parser.load, build_report=batch.profile.matcher.build_report)
    result = Results()
    cpu = process_time()
    start, first = perf_counter(), batch.io_bytes()
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_write_stage.py")
    count = suite.countTestCases()
    if count != 103 or sys.modules["test_write_stage"].accept_write is not writer.accept_write:
        raise ValueError("Wrong test selection")
    with patch.object(writer, "match_signatures", hooks):
        suite.run(result)
    seconds, last = perf_counter()-start, batch.io_bytes()
    cpu = process_time() - cpu
    check(tree, tip)
    if (not result.wasSuccessful() or result.testsRun != count or len(set(result.rows)) != count
            or len(result.rows) != count or result.skipped or result.expectedFailures):
        raise RuntimeError((result.errors, result.failures, result.skipped))
    payload = "".join(name+"\tok\n" for name in result.rows).encode()
    digest = sha256(payload).hexdigest()
    if digest != EXPECTED:
        raise ValueError("Different module projection from v0.27" if settings
                         else "Different module projection from v0.26")
    metrics = dict(tip=tip, tests=count, sha256=digest, calls=parser.calls,
                   peak_mib=batch.peak_mib(), seconds=round(seconds, 3),
                   read_write_bytes=[b-a for a, b in zip(first, last)] if first else None)
    if settings:
        hooks.verify()
        metrics.update(worker="GuardedWorker", skipped=len(result.skipped),
                       loads=hooks.loads, reports=hooks.reports, cpu_seconds=round(cpu, 3))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
