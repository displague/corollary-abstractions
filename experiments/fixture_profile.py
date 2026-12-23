"""Opt-in wall-clock breakdown for serial unittest runs. See ADR 0164.

    python -B -m experiments.fixture_profile tests.test_asking_lessons --json run.json
    python -B -m experiments.fixture_profile --discover tests --json discovery.json

Use --ordinary to keep the ordered outcome log without the timing hooks.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import unittest
from time import perf_counter_ns


class Outcomes(unittest.TextTestResult):
    """Keep repeated IDs, fixture errors and failing subtests in callback order."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = []
        self.started = []

    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)

    def addSuccess(self, test):
        self.outcomes.append([test.id(), "ok"])
        super().addSuccess(test)

    def addFailure(self, test, err):
        self.outcomes.append([test.id(), "failure"])
        super().addFailure(test, err)

    def addError(self, test, err):
        self.outcomes.append([test.id(), "error"])
        super().addError(test, err)

    def addSkip(self, test, reason):
        self.outcomes.append([test.id(), "skipped", str(reason)])
        super().addSkip(test, reason)

    def addExpectedFailure(self, test, err):
        self.outcomes.append([test.id(), "expected failure"])
        super().addExpectedFailure(test, err)

    def addUnexpectedSuccess(self, test):
        self.outcomes.append([test.id(), "unexpected success"])
        super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            status = "failure" if issubclass(err[0], test.failureException) else "error"
            self.outcomes.append([subtest.id(), status])
        super().addSubTest(test, subtest, err)


class FixtureSuite(unittest.TestSuite):
    """Label unittest's own fixture dispatch without changing the tested objects."""

    def _handleClassSetUp(self, test, result):
        with result.label("setUpClass", type(test)):
            super()._handleClassSetUp(test, result)

    def _tearDownPreviousClass(self, test, result):
        with result.label("tearDownClass", result._previousTestClass):
            super()._tearDownPreviousClass(test, result)

    def _handleModuleFixture(self, test, result):
        # The superclass calls _handleModuleTearDown before entering setup.
        with result.label("setUpModule", type(test).__module__):
            super()._handleModuleFixture(test, result)

    def _handleModuleTearDown(self, result):
        with result.label("tearDownModule", self._get_previous_module(result)):
            super()._handleModuleTearDown(result)


class Profile(Outcomes):
    """CPython brackets actual fixture work and cases with stdout hooks.

    These hooks run even with buffering off. Skipped dispatch branches never
    enter them. Failed setup includes any immediate cleanup. Teardown includes
    normal cleanup, even when there is no user-defined teardown function.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.intervals = []
        self._label = None
        self._begin = None

    @contextmanager
    def label(self, phase, owner):
        previous = self._label
        self._label = (phase, owner)
        try:
            yield
        finally:
            self._label = previous

    def startTest(self, test):
        self._label = ("case", test.id())
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        self._label = None

    def _setupStdout(self):
        super()._setupStdout()
        if self._label is None or self._begin is not None:
            raise RuntimeError("unsupported suite or overlapping unittest intervals")
        self._begin = perf_counter_ns()

    def _restoreStdout(self):
        end = perf_counter_ns()
        phase, owner = self._label
        if isinstance(owner, type):
            owner = f"{owner.__module__}.{owner.__qualname__}"
        self.intervals.append({"phase": phase, "id": owner, "ns": end - self._begin})
        self._begin = None
        super()._restoreStdout()

    def breakdown(self, wall_ns):
        cases = [r for r in self.intervals if r["phase"] == "case"]
        if self._begin is not None or [r["id"] for r in cases] != self.started:
            raise RuntimeError("incomplete unittest timing coverage")
        case_ns = sum(r["ns"] for r in cases)
        fixture_ns = sum(r["ns"] for r in self.intervals if r["phase"] != "case")
        unallocated = wall_ns - case_ns - fixture_ns
        if unallocated < 0:
            raise RuntimeError("overlapping unittest timings")
        return dict(case_ns=case_ns, fixture_ns=fixture_ns,
                    unallocated_ns=unallocated, intervals=self.intervals)


def measure(targets, *, discover=None, pattern=None, ordinary=False, stream=None):
    loader = unittest.TestLoader()
    if not ordinary:
        loader.suiteClass = FixtureSuite
    before = perf_counter_ns()
    if discover:
        suite = loader.discover(discover, pattern=pattern or "test*.py")
    else:
        suite = loader.loadTestsFromNames(targets)
    load_ns = perf_counter_ns() - before
    runner = unittest.TextTestRunner(
        stream=stream, resultclass=Outcomes if ordinary else Profile, verbosity=0,
    )
    begin = perf_counter_ns()
    result = runner.run(suite)
    wall_ns = perf_counter_ns() - begin
    # Mirror unittest.main, including empty discovery and skipped setup.
    exit_code = 0 if result.wasSuccessful() else 1
    if not exit_code and not result.testsRun and not result.skipped:
        exit_code = 5
    report = dict(ordinary=ordinary, targets=targets, discover=discover, pattern=pattern,
                  load_ns=load_ns, wall_ns=wall_ns, successful=exit_code == 0, exit_code=exit_code,
                  tests=result.testsRun, started=result.started, outcomes=result.outcomes)
    if not ordinary:
        report.update(result.breakdown(wall_ns))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("targets", nargs="*")
    parser.add_argument("--discover", metavar="DIR")
    parser.add_argument("--pattern", help="optional discovery file pattern")
    parser.add_argument("--ordinary", action="store_true")
    parser.add_argument("--json", type=Path, help="new output file (default stdout)")
    args = parser.parse_args()
    if bool(args.targets) == bool(args.discover):
        parser.error("specify named targets or --discover DIR")
    if args.pattern and not args.discover:
        parser.error("--pattern requires --discover")
    if args.json and args.json.exists():
        parser.error("choose a new output file")
    driver = Path(__file__).resolve()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=driver.parents[1],
                                   text=True).strip()
    source = driver.read_text(encoding="utf-8").encode("utf-8")
    report = measure(args.targets, discover=args.discover, pattern=args.pattern,
                     ordinary=args.ordinary)
    report.update(base_head=head, python=platform.python_version(),
                  driver_sha256=hashlib.sha256(source).hexdigest())
    if args.json:
        with args.json.open("x", encoding="utf-8", newline="\n") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
    else:
        print(json.dumps(report, indent=2))
    return report["exit_code"]


if __name__ == "__main__":
    if not __package__:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    raise SystemExit(main())
