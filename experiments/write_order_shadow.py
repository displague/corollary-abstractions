"""Run once per direction from the same clean af95758 checkout in fresh processes.

Prediction before replay: 103 successes, 58 comparisons, one direct summary,
117 matching reports, 3,222 corpus visits, one injected receipt failure and
under 1,200 seconds per direction. Expect 87 parses forward. Compare receipt
bytes without normalizing even temporary names that might cause differences.
"""
from contextlib import redirect_stdout
from functools import partial
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import zip_longest
import json
import math
import os
from pathlib import Path
import re
import sys
from time import perf_counter, process_time
import unittest
from unittest.mock import patch

if __package__:
    from . import write_module_shadow as prior
else:
    import write_module_shadow as prior


# SHA-256 of compact, sorted JSON for trace in results/write_settings.json.
TRACE = "852067c8bc936eb94c6ecf5028468197eec016a7ac1d2f3e3c8fafb57911624f"
ROLLBACK = ("test_write_stage.AcceptedWriteApplicationTests."
            "test_receipt_failure_rolls_the_application_back")


def digest(rows):
    return sha256("".join(name + "\tok\n" for name in rows).encode()).hexdigest()


def cases(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from cases(test)
        else:
            yield test


class Observations(prior.SettingsHooks):
    """Hash real returns before callers can mutate them. Verify outside WRITE."""
    def __init__(self, batch):
        super().__init__(batch)
        self.fingerprint = batch.fingerprint
        self.report_hashes = {}
        self.receipts = {}
        self.observing = False

    def startTest(self, test):
        super().startTest(test)
        self.report_hashes[self.current] = []
        self.receipts[self.current] = []

    def build_report(self, nodes, problems):
        result = super().build_report(nodes, problems)
        try:
            value = self.fingerprint(result)
        except Exception:
            # WRITE may turn exceptions into normal refusals. Fail validation later.
            value = None
        self.report_hashes.setdefault(self.current, []).append(value)
        return result

    def fixture_patch(self, target, *args, **kwargs):
        # ROLLBACK replaces the instrumented function itself. Wrap that side
        # effect too, preserving its mock and its exception. Its successful
        # staging write delegates to the already wrapped real writer.
        if target == "write_stage._write_receipt_atomic":
            kwargs["side_effect"] = partial(self.observe, kwargs["side_effect"], True)
        return patch(target, *args, **kwargs)

    def observe(self, write, injected, staging_dir, expected, name, payload):
        if self.observing:
            return write(staging_dir, expected, name, payload)
        event = dict(name=sha256(name.encode()).hexdigest(), accepted=name.endswith(".accepted.json"),
                     payload=sha256(payload).hexdigest(), injected=injected, raised=None, readback=None)
        self.receipts.setdefault(self.current, []).append(event)
        self.observing = True
        try:
            result = write(staging_dir, expected, name, payload)
        except BaseException as exc:
            event["raised"] = type(exc).__name__
            raise
        finally:
            self.observing = False
        try:
            event["readback"] = sha256((staging_dir / name).read_bytes()).hexdigest()
        except OSError:
            pass  # A missing readback invalidates the log after the test returns.
        return result


def require(condition, message):
    if not condition:
        raise ValueError(message)


def valid_hash(value):
    return isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value) is not None


def validate(log, order):
    """Check saved evidence independently of dict key order and the exit code."""
    require(order in ("forward", "reverse") and log["order"] == order
            and log["tip"] == prior.SETTINGS_TIP and log["worker"] == "GuardedWorker"
            and log["verdict"] == "passed" and valid_hash(log["checkout_sha256"]), "worker")
    rows = log["rows"]
    canonical = rows if order == "forward" else rows[::-1]
    require(isinstance(rows, list) and log["tests"] == log["successes"] == len(rows) == 103
            and log["skipped"] == 0 and log["execution_sha256"] == digest(rows)
            and log["sha256"] == digest(canonical) == prior.EXPECTED, "roster")
    calls = log["calls"]
    require(log["loads"] == log["reports"] == 117 and log["deltas"] == 58
            and set(calls) == {"parsed", "reused"}
            and all(type(n) is int and n > 0 for n in calls.values())
            and sum(calls.values()) == 3222, "matcher counters")
    trace = log["trace"]
    require(sha256(json.dumps(trace, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            == TRACE, "matcher trace")
    require(set(rows) == set(trace) == set(log["report_hashes"]) == set(log["receipts"]), "coverage")
    for name in rows:
        reports, receipts = log["report_hashes"][name], log["receipts"][name]
        require(isinstance(reports, list) and len(reports) == trace[name].count("report")
                and all(map(valid_hash, reports)), "report evidence")
        require(isinstance(receipts, list), "receipt list")
        if name == ROLLBACK:
            require([r["accepted"] for r in receipts] == [False, True], "rollback receipts")
        for event in receipts:
            require(set(event) == {"name", "accepted", "payload", "injected", "raised", "readback"}
                    and valid_hash(event["name"]) and valid_hash(event["payload"])
                    and type(event["accepted"]) is bool
                    and event["injected"] is (name == ROLLBACK), "receipt evidence")
            if name == ROLLBACK and event["accepted"]:
                require(event["raised"] == "OSError" and event["readback"] is None, "injected error")
            else:
                require(event["raised"] is None and event["readback"] == event["payload"], "readback")
    require(log["receipt_calls"] == sum(map(len, log["receipts"].values())) > 2, "receipt count")
    for key in ("seconds", "cpu_seconds", "peak_mib"):
        value = log[key]
        require(type(value) in (int, float) and math.isfinite(value) and value > 0, key)
    io = log["read_write_bytes"]
    require(isinstance(io, list) and len(io) == 2
            and all(type(n) is int and n >= 0 for n in io), "logical I/O")


def compare(forward, reverse):
    """Return differing zero-based positions, including extra or missing calls."""
    validate(forward, "forward")
    validate(reverse, "reverse")
    require(forward["checkout_sha256"] == reverse["checkout_sha256"], "different checkout")
    differences = {}
    for name in forward["rows"]:
        changed = {}
        for field in ("report_hashes", "receipts"):
            pairs = zip_longest(forward[field][name], reverse[field][name])
            indices = [i for i, (a, b) in enumerate(pairs) if a != b]
            if indices:
                changed[field] = indices
        if changed:
            differences[name] = changed
    return dict(tests=len(forward["rows"]), differences=differences,
                forward_calls=forward["calls"], reverse_calls=reverse["calls"])


def projection(directory):
    """Retain raw log digests and comparable evidence without local paths."""
    records = {}
    logs = []
    for name in ("forward", "reverse"):
        raw = (directory/f"orderwrite-{name}.json").read_bytes()
        log = json.loads(raw)
        validate(log, name)
        logs.append(log)
        def canonical(field):
            data = json.dumps(log[field], sort_keys=True, separators=(",", ":"))
            return sha256(data.encode()).hexdigest()
        events = [e for rows in log["receipts"].values() for e in rows]
        keys = ("tip", "sha256", "execution_sha256", "reports", "deltas", "receipt_calls",
                "seconds", "cpu_seconds", "peak_mib", "read_write_bytes")
        records[name] = dict(**{k: log[k] for k in keys}, log_sha256=sha256(raw).hexdigest(),
                             reports_sha256=canonical("report_hashes"),
                             receipts_sha256=canonical("receipts"),
                             readbacks=sum(e["readback"] == e["payload"] for e in events),
                             failures=sum(e["raised"] is not None for e in events))
    return dict(**compare(*logs), observations=records)


def replay(metrics):
    tree = Path.cwd().resolve()
    tip = metrics["tip"]
    prior.check(tree, tip)
    sys.path[:1] = [str(tree), str(tree / "tests")]
    spec = spec_from_file_location("experiments.write_batch", Path(__file__).with_name("write_batch.py"))
    batch = module_from_spec(spec)
    spec.loader.exec_module(batch)
    writer = batch.profile.writer
    hooks = Observations(batch)
    cpu, start, first = process_time(), perf_counter(), batch.io_bytes()
    suite = unittest.defaultTestLoader.discover("tests", pattern="test_write_stage.py")
    tests = list(cases(suite))
    fixture = sys.modules["test_write_stage"]
    prior.check(tree, tip)
    require(batch.ROOT == tree and fixture.accept_write is writer.accept_write
            and Path(fixture.__file__).resolve() == tree / "tests" / "test_write_stage.py"
            and Path(writer.__file__).resolve() == tree / "scripts" / "write_stage.py"
            and Path(batch.profile.matcher.__file__).resolve() == tree / "scripts" / "match_signatures.py",
            "fixture imports")
    require(len(tests) == 103 and digest(t.id() for t in tests) == prior.EXPECTED, "discovery")
    if metrics["order"] == "reverse":
        tests.reverse()
    receipt = partial(hooks.observe, writer._write_receipt_atomic, False)
    with (patch.object(writer, "match_signatures", hooks),
          patch.object(writer, "_measure_matcher_delta", hooks.measure_delta),
          patch.object(writer, "_write_receipt_atomic", receipt),
          patch.object(fixture, "patch", hooks.fixture_patch)):
        unittest.TestSuite(tests).run(hooks)
    seconds, last, cpu_seconds = perf_counter() - start, batch.io_bytes(), process_time() - cpu
    rows = hooks.rows
    canonical = rows if metrics["order"] == "forward" else rows[::-1]
    metrics.update(checkout_sha256=sha256(os.fsencode(tree)).hexdigest(),
                   tests=hooks.testsRun, successes=len(rows), skipped=len(hooks.skipped),
                   rows=rows, sha256=digest(canonical), execution_sha256=digest(rows),
                   worker="GuardedWorker", calls=hooks.parser.calls, loads=hooks.loads,
                   reports=hooks.reports, deltas=hooks.deltas, trace=hooks.trace,
                   report_hashes=hooks.report_hashes, receipts=hooks.receipts,
                   receipt_calls=sum(map(len, hooks.receipts.values())),
                   seconds=round(seconds, 3), cpu_seconds=round(cpu_seconds, 3),
                   peak_mib=batch.peak_mib(),
                   read_write_bytes=[b-a for a, b in zip(first, last)] if first else None)
    prior.check(tree, tip)
    require(hooks.wasSuccessful() and not hooks.expectedFailures
            and rows == [test.id() for test in tests], "suite")
    hooks.verify()
    validate(dict(metrics, verdict="passed"), metrics["order"])


def main():
    metrics = dict(tip=prior.SETTINGS_TIP, verdict="failed")
    try:
        require(sys.argv[1:] in (["forward"], ["reverse"]), "direction")
        metrics["order"] = sys.argv[1]
        with open(os.devnull, "w") as sink, redirect_stdout(sink):
            replay(metrics)
        metrics["verdict"] = "passed"
    except Exception as exc:
        metrics["failure"] = type(exc).__name__
    print(json.dumps(metrics, indent=2))
    return int(metrics["verdict"] != "passed")


if __name__ == "__main__":
    sys.exit(main())
