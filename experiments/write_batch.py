"""Opt-in real WRITE batch. Each worker launches in a separate interpreter."""
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from types import FunctionType, SimpleNamespace
import unittest
from unittest.mock import patch

from . import writer_profile as profile
from .release_shadow_replay import peak_mib

ROOT = profile.ROOT
METHODS = (
    "AcceptedWriteApplicationTests.test_accept_then_refuse_end_to_end",
    "AcceptedWriteApplicationTests.test_mid_corpus_write_failure_leaves_tree_byte_identical",
    "ValidationAndDeltaTests.test_wrong_matcher_delta_is_refused_though_everything_else_passes",
)


class WorkerParser:
    """One private preceding snapshot for one fixed, single-threaded matcher."""
    def __init__(self):
        self.previous = {}
        self.calls = Counter()

    def load(self, data_dir):
        current, nodes, problems = {}, [], []
        for path in sorted(data_dir.glob("*/nodes.json")):
            key = path.relative_to(data_dir).as_posix()
            text = path.read_text(encoding="utf-8")
            old = self.previous.get(key)
            if old is not None and old[0] == text:
                pair = old[1]
                self.calls["reused"] += 1
            else:
                pair = profile.matcher.load_nodes(profile.CapturedCorpus(path, text))
                self.calls["parsed"] += 1
            current[key] = (text, pair)
            nodes.extend(pair[0])
            problems.extend(pair[1])
        self.previous = current
        return deepcopy((nodes, problems))


class SettingsWorker(WorkerParser):
    """Negative-control experiment. Restrict reuse to one fixed matcher implementation."""
    settings = (
        "RELATIONS", "SYMMETRIC_RELATIONS", "BIG_OP_PREFIXES", "HEAD_ALGEBRA",
        "COMMUTATIVE", "COMMUTATIVE_CALL_HEADS", "TOKEN_RE", "GLYPH_EQUIVALENTS",
        "SHAPE_ARRANGEMENT_BUDGET", "PARAMETER_LIKE", "HEAD_ALIASES",
        "TIME_REVERSE_HEADS", "ALIASED_COMMUTATIVE_CALL_HEADS",
    )

    def __init__(self):
        super().__init__()
        self.snapshot = None

    def load(self, data_dir):
        settings = tuple(getattr(profile.matcher, key) for key in self.settings)
        if settings != self.snapshot:
            self.previous = {}
            self.snapshot = deepcopy(settings)
        return super().load(data_dir)


class GuardedWorker(SettingsWorker):
    """Cache only with the original runtime limits and matcher implementation."""

    def __init__(self):
        super().__init__()
        self.limits = self._limits()
        self.bindings = self._bindings()

    @staticmethod
    def _limits():
        digits = getattr(sys, "get_int_max_str_digits", None)
        return sys.getrecursionlimit(), digits() if digits else None

    @staticmethod
    def _bindings():
        # Hold actual references so replacing a function and recycling its
        # object ID cannot look like a hit. Include method and code swaps.
        matcher = profile.matcher
        bindings = [matcher, matcher.json.loads]
        for owner in (matcher, matcher.Parser):
            for _, value in sorted(vars(owner).items()):
                if callable(value):
                    bindings.append(value)
                    if isinstance(value, FunctionType):
                        # The pinned parser has only immutable defaults.
                        bindings.extend((value.__code__, value.__defaults__, value.__kwdefaults__))
        return bindings

    def load(self, data_dir):
        current = self._bindings()
        if (self._limits() != self.limits or len(current) != len(self.bindings)
                or any(a is not b for a, b in zip(current, self.bindings))):
            # Never split input for a different parser. Drop the old table
            # before delegating, even if the ordinary load then raises.
            self.previous = {}
            self.calls["fallback_loads"] += 1
            return profile.matcher.load_nodes(data_dir)
        return super().load(data_dir)


def io_bytes():
    if os.name != "nt":
        return None
    import ctypes
    # Read, write and other operation counts, then transfer byte counts.
    values = (ctypes.c_uint64 * 6)()
    if not ctypes.windll.kernel32.GetProcessIoCounters(ctypes.c_void_p(-1), ctypes.byref(values)):
        raise ctypes.WinError()
    return values[3:5]


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def measure(shared):
    sys.path.insert(0, str(ROOT/"tests"))
    import test_write_stage as fixture
    writer = profile.writer
    if fixture.accept_write is not writer.accept_write:
        raise ValueError("Different writer modules")
    parser = WorkerParser()
    load = parser.load if shared else profile.matcher.load_nodes
    reports, receipts, outcomes, timings = [], [], [], []
    calls = Counter()
    raw_accept, raw_receipt = fixture.accept_write, writer._write_receipt_atomic
    raw_validate = writer._validate_data

    def measured_load(directory):
        start = perf_counter()
        pair = load(directory)
        timings.append(round(perf_counter()-start, 4))
        return pair

    def report(nodes, issues):
        result = profile.matcher.build_report(nodes, issues)
        reports.append(fingerprint(result))
        return result

    def validate(*args, **kwargs):
        result = raw_validate(*args, **kwargs)
        calls["validated"] += 1
        return result

    def receipt(directory, expected, name, payload):
        raw_receipt(directory, expected, name, payload)
        if (directory/name).read_bytes() != payload:
            raise ValueError("Receipt readback failed")
        receipts.append([name, json.loads(payload)["outcome"], sha256(payload).hexdigest()])

    def accept(candidate, root, staging):
        if root.resolve() == ROOT or not root.parent.name.startswith("write-stage-test-"):
            raise ValueError("Expected a disposable fixture")
        before = writer.working_tree_file_digests(root)
        try:
            stage, applied = raw_accept(candidate, root, staging)
        except OSError as error:
            if str(error) != "crash before the atomic corpus rename":
                raise
            if before != writer.working_tree_file_digests(root):
                raise ValueError("Rollback failed") from error
            outcomes.append(["rolled back", fingerprint(before)])
            raise
        after = writer.working_tree_file_digests(root)
        changed = {k for k in before.keys() | after.keys() if before.get(k) != after.get(k)}
        expected = {fixture.SEED, f"data/{fixture.CORPUS}/nodes.json"} if applied else set()
        if changed != expected:
            raise ValueError("Unexpected application delta")
        outcomes.append([applied.outcome if applied else stage.outcome, fingerprint(after)])
        return stage, applied

    suite = unittest.defaultTestLoader.loadTestsFromNames(list(METHODS), fixture)
    if [case.id() for group in suite for case in group] != ["test_write_stage."+m for m in METHODS]:
        raise ValueError("Unexpected test roster")
    result = unittest.TestResult()
    hooks = SimpleNamespace(load_nodes=measured_load, build_report=report)
    with ExitStack() as stack:
        stack.enter_context(patch.object(writer, "match_signatures", hooks))
        stack.enter_context(patch.object(writer, "_write_receipt_atomic", receipt))
        stack.enter_context(patch.object(writer, "_validate_data", validate))
        stack.enter_context(patch.object(fixture, "accept_write", accept))
        start, initial = perf_counter(), io_bytes()
        suite.run(result)
        end, final = perf_counter(), io_bytes()
    if (result.testsRun != len(METHODS) or result.expectedFailures or result.skipped
            or not result.wasSuccessful()):
        raise RuntimeError((result.errors, result.failures, result.skipped))
    if ([r[1] for r in receipts] != [writer.STAGED_CANDIDATE, writer.ACCEPTED, writer.REFUSED,
                                    writer.STAGED_CANDIDATE, writer.REFUSED]
            or [r[0] for r in outcomes] != [writer.ACCEPTED, writer.REFUSED, "rolled back"]
            or len(timings) != 8 or len(reports) != 8 or calls["validated"] != 4):
        raise ValueError((receipts, outcomes, timings, calls))
    evidence = dict(reports=reports, receipts=receipts, outcomes=outcomes, methods=METHODS, calls=calls)
    return dict(evidence=evidence, loads_s=timings, suite_s=round(end-start, 4),
                peak_mib=peak_mib(), parsed=parser.calls if shared else None,
                read_write_bytes=[b-a for a, b in zip(initial, final)] if initial is not None else None)


def clean():
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=ROOT).strip()
    if git("status", "--porcelain"):
        raise ValueError("Need a quiet, clean checkout")
    return git("rev-parse", "HEAD").decode()


def compare(original, shared):
    if original["evidence"] != shared["evidence"]:
        raise ValueError("Batch evidence changed")
    return dict(evidence=original["evidence"], **{
        key: {k: v for k, v in row.items() if k != "evidence"}
        for key, row in (("ordinary", original), ("shared", shared))})


def main():
    tip = clean()
    if sys.argv[1:] in (["ordinary"], ["shared"]):
        print(json.dumps(measure(sys.argv[1] == "shared")))
        return
    if sys.argv[1:]:
        raise SystemExit("usage: python -B -m experiments.write_batch")
    results = []
    for mode in ("ordinary", "shared"):
        start = perf_counter()
        raw = subprocess.check_output([sys.executable, "-B", "-X", "utf8", "-m",
                                       "experiments.write_batch", mode], cwd=ROOT, timeout=2400)
        elapsed = round(perf_counter()-start, 4)
        if clean() != tip:
            raise ValueError("Changed checkout")
        results.append(dict(json.loads(raw), launch_to_exit_s=elapsed))
        print(mode, elapsed, "seconds", file=sys.stderr, flush=True)
    print(json.dumps(dict(tip=tip, **compare(*results)), indent=2))


if __name__ == "__main__":
    main()
