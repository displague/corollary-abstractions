"""Replay the original WRITE worker or --settings from its pinned checkout."""
from contextlib import ExitStack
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
STANDALONE = "test_write_stage.ValidationAndDeltaTests.test_every_matcher_summary_key_is_gated"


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


class SettingsHooks(Results):
    """Record calls without raising verification errors inside the writer."""

    def __init__(self, batch):
        super().__init__()
        self.parser = batch.GuardedWorker()
        self.report = batch.profile.matcher.build_report
        self.delta = batch.profile.writer._measure_matcher_delta
        self.loads = self.reports = self.deltas = 0
        self.trace = {}
        self.current = "<outside test>"
        self.pending = None

    def startTest(self, test):
        super().startTest(test)
        self.current = test.id()
        self.trace[self.current] = []

    def stopTest(self, test):
        self.current = "<outside test>"
        self.pending = None
        super().stopTest(test)

    def measure_delta(self, *args, **kwargs):
        events = self.trace.setdefault(self.current, [])
        events.append("delta")
        result = self.delta(*args, **kwargs)
        events.append("return")
        self.deltas += 1
        return result

    def load_nodes(self, directory):
        events = self.trace.setdefault(self.current, [])
        events.append("load failed")
        self.pending = self.parser.load(directory)
        events[-1] = "load"
        self.loads += 1
        return self.pending

    def build_report(self, nodes, problems):
        events = self.trace.setdefault(self.current, [])
        events.append("report failed")
        same = (self.pending is not None and nodes is self.pending[0]
                and problems is self.pending[1])
        self.pending = None
        result = self.report(nodes, problems)
        events[-1] = "report" if same else "wrong report inputs"
        self.reports += 1
        return result

    def verify(self):
        if list(self.trace) != self.rows or STANDALONE not in self.trace:
            raise ValueError("Matcher trace does not cover the successful roster")
        for name, events in self.trace.items():
            pair = ["load", "report"]
            comparison = ["delta", *pair, *pair, "return"]
            expected = pair if name == STANDALONE else comparison * events.count("delta")
            if events != expected:
                raise ValueError(("Unexpected matcher sequence", name, events))
        calls = self.parser.calls
        if (not self.deltas or self.loads != self.reports
                or not calls["parsed"] or not calls["reused"] or calls["fallback_loads"]):
            raise ValueError(("Unexpected matcher activity", self.loads, self.reports, calls))


def finish(tree, result, metrics, settings):
    """Keep the measurements even when a post-run assumption fails."""
    try:
        check(tree, metrics["tip"])
        count = metrics["tests"]
        if (not result.wasSuccessful() or result.testsRun != count or len(set(result.rows)) != count
                or len(result.rows) != count or result.skipped or result.expectedFailures):
            raise RuntimeError((result.errors, result.failures, result.skipped))
        if metrics["sha256"] != EXPECTED:
            raise ValueError("Different module projection from v0.27" if settings
                             else "Different module projection from v0.26")
        if settings:
            result.verify()
    except Exception:
        if settings:
            print(json.dumps(dict(metrics, verdict="failed"), indent=2), flush=True)
        raise
    if settings:
        metrics["verdict"] = "passed"
    print(json.dumps(metrics, indent=2))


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
    result = hooks if settings else Results()
    cpu = process_time()
    start, first = perf_counter(), batch.io_bytes()
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_write_stage.py")
    count = suite.countTestCases()
    if count != 103 or sys.modules["test_write_stage"].accept_write is not writer.accept_write:
        raise ValueError("Wrong test selection")
    with ExitStack() as stack:
        stack.enter_context(patch.object(writer, "match_signatures", hooks))
        if settings:
            stack.enter_context(patch.object(writer, "_measure_matcher_delta", hooks.measure_delta))
        suite.run(result)
    seconds, last = perf_counter()-start, batch.io_bytes()
    cpu = process_time() - cpu
    payload = "".join(name+"\tok\n" for name in result.rows).encode()
    digest = sha256(payload).hexdigest()
    metrics = dict(tip=tip, tests=count, sha256=digest, calls=parser.calls,
                   peak_mib=batch.peak_mib(), seconds=round(seconds, 3),
                   read_write_bytes=[b-a for a, b in zip(first, last)] if first else None)
    if settings:
        metrics.update(worker="GuardedWorker", skipped=len(result.skipped),
                       successes=len(result.rows), loads=hooks.loads, reports=hooks.reports,
                       deltas=hooks.deltas, cpu_seconds=round(cpu, 3), trace=hooks.trace)
    finish(tree, result, metrics, settings)


if __name__ == "__main__":
    main()
