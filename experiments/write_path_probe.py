"""Isolate the six receipt differences in write_order_shadow's two saved logs.

Run this external driver from the clean af95758 checkout with the private
log directory as argument. Predict 24 successes, 28 raw receipt readbacks,
no matcher comparisons, and zero order differences at either fixed path.
Changing only the MiniRepo directory should change six of seven names and
payloads per order. Expect six different seed hashes, one changed corpus,
one unchanged relative control, and identical outcome and integrity fields.
Neither receipt bytes nor candidate identities are normalized.
"""

from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

if __package__:
    from . import write_order_shadow as order
else:
    import write_order_shadow as order


require = order.require
TIP = order.prior.SETTINGS_TIP
CASES = (
    "test_write_stage.AcceptedWriteApplicationTests.test_acceptance_never_executes_candidate_code",
    "test_write_stage.MaliciousPathTests.test_absolute_or_traversing_corpus_cannot_escape_scratch",
    *("test_write_stage.WorkingTreeIntegrityTests.test_candidate_code_targeting_"
      + name + "_never_executes" for name in ("prover", "root", "schema", "scripts")),
)
PINS = {
    "forward": "b63f13f6b493d994cd757f950f37db4188d3c7c6ad413db28b304956b2baa075",
    "reverse": "0dcdccbf722d86a95867ca4da9d38babbb485ae7a3089bfde81f916e97a67061",
}


def inputs(directory, tree, *, replicate=False):
    """A replication may have fresh log hashes, never a different contrast."""
    require(type(replicate) is bool, "expected boolean replicate flag")
    logs = []
    hashes = {}
    for direction, pin in PINS.items():
        raw = (directory/f"orderwrite-{direction}.json").read_bytes()
        hashes[direction] = sha256(raw).hexdigest()
        require(replicate or hashes[direction] == pin, "different saved evidence")
        logs.append(json.loads(raw))
    differences = order.compare(*logs)["differences"]
    require(differences == {k: {"receipts": [0]} for k in CASES}, "different contrast")
    for log in logs:
        require(log["checkout_sha256"] == sha256(os.fsencode(tree)).hexdigest(), "checkout")
        for name in CASES:
            require(not log["trace"][name] and len(log["receipts"][name]) == 1+(name == CASES[1]),
                    "unexpected matcher or receipt count")
    for name in CASES:
        first, second = (log["receipts"][name][0] for log in logs)
        require({field for field in first if first[field] != second[field]}
                == {"name", "payload", "readback"}, "different receipt fields")
    return dict(zip(PINS, logs, strict=True)), hashes


def identity(path, parent):
    """Check ownership before cleanup, including replacement by a junction."""
    require(path.is_absolute() and path.parent == parent and not path.is_symlink()
            and not getattr(path, "is_junction", lambda: False)()
            and path.resolve(strict=True) == path and path.is_dir(), "unexpected temporary path")
    s = path.stat()
    return s.st_dev, s.st_ino


class Capture:
    """Only replace the fixture's private reference to tempfile.

    Observe calls by code identity. No writer, candidate, matcher, mock,
    test assertion or receipt function is replaced. Read real files only
    after each test has finished, before that test's MiniRepo is removed.
    """

    def __init__(self, parent, tag, names, writer):
        require(tag in ("a", "b"), "unknown path")
        self.parent, self.path, self.names = parent, parent/tag, names
        self.stage = writer.stage_write.__code__
        self.write = writer._write_receipt_atomic.__code__
        self.delta = writer._measure_matcher_delta.__code__
        self.results = {}
        self.matcher_calls = 0
        self.active = False

    def observe(self, frame, event, arg):
        if event != "call":
            return
        code = frame.f_code
        if code is self.delta:
            self.matcher_calls += 1
        elif code is self.stage:
            self.proposals.append(frame.f_locals["candidate"])
        elif code is self.write:
            data = frame.f_locals
            self.calls.append((data["staging_dir"], data["name"], data["payload"]))

    def directory(self, *, prefix):
        require(prefix == "write-stage-test-" and not self.active, "unexpected temporary request")
        self.path.mkdir()
        self.owner = identity(self.path, self.parent)
        self.proposals, self.calls = [], []
        self.active = True
        return SimpleNamespace(name=str(self.path), cleanup=self.close)

    def close(self):
        require(self.active and identity(self.path, self.parent) == self.owner, "changed fixture")
        try:
            test = self.names[len(self.results)]
            staging = self.path/"repo"/"staging"
            require(staging.resolve(strict=True) == staging and len(self.calls) == 1+(test == CASES[1]),
                    "unexpected staging")
            captured = []
            for candidate, (directory, name, payload) in zip(self.proposals, self.calls, strict=True):
                require(directory == staging and name == candidate.record_id+".json", "receipt name")
                path = staging/name
                require(path.resolve(strict=True) == path and path.read_bytes() == payload, "readback")
                receipt = json.loads(payload)
                require(receipt["record_id"] == candidate.record_id and receipt["matcher_delta"] is None
                        and receipt["working_tree_integrity"]["byte_identical"] is True, "record")
                captured.append(dict(name=sha256(name.encode()).hexdigest(),
                                     payload=sha256(payload).hexdigest(),
                                     candidate=candidate.payload(), receipt=receipt))
            self.results[test] = captured
        finally:
            require(identity(self.path, self.parent) == self.owner, "replaced fixture")
            shutil.rmtree(self.path)
            self.active = False


def replay(parent, tag, names, fixture, writer):
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    require([test.id() for test in order.cases(suite)] == list(names), "unexpected cases")
    probe = Capture(parent, tag, names, writer)
    result = order.prior.Results()
    require(sys.getprofile() is None, "existing observer")
    with patch.object(fixture, "tempfile", SimpleNamespace(TemporaryDirectory=probe.directory)):
        sys.setprofile(probe.observe)
        try:
            suite.run(result)
        finally:
            sys.setprofile(None)
    require(result.wasSuccessful() and not result.skipped and result.rows == list(names)
            and list(probe.results) == list(names) and not probe.active, "test failure")
    return probe.results, probe.matcher_calls


def comparison(left, right):
    """Diff raw hashes first. Field counts explain, but never excuse, a mismatch."""
    changed, candidates, receipts = [], Counter(), Counter()
    names = payloads = 0
    require(set(left) == set(right) == set(CASES), "incomplete cohort")
    for i, name in enumerate(CASES):
        for j, (a, b) in enumerate(zip(left[name], right[name], strict=True)):
            if a["name"] != b["name"] or a["payload"] != b["payload"]:
                changed.append([i, j])
            names += a["name"] != b["name"]
            payloads += a["payload"] != b["payload"]
            for key, counts in (("candidate", candidates), ("receipt", receipts)):
                x, y = a[key], b[key]
                counts.update(k for k in x.keys() | y.keys() if k not in x or k not in y or x[k] != y[k])
    return dict(names=names, payloads=payloads, changed=len(changed),
                positions_sha256=sha256(json.dumps(changed).encode()).hexdigest(),
                same_positions_as_saved=changed == [[i, 0] for i in range(len(CASES))],
                candidate_fields=dict(candidates), receipt_fields=dict(receipts))


def run(directory, *, replicate=False):
    tree = Path.cwd().resolve()
    order.prior.check(tree, TIP)
    logs, hashes = inputs(directory, tree, replicate=replicate)
    sys.path[:1] = [str(tree), str(tree/"tests")]
    import test_write_stage as fixture
    import write_stage as writer
    require(Path(fixture.__file__).resolve() == tree/"tests"/"test_write_stage.py"
            and Path(writer.__file__).resolve() == tree/"scripts"/"write_stage.py"
            and fixture.stage_write is writer.stage_write and fixture.accept_write is writer.accept_write,
            "unexpected fixture or writer")
    start = perf_counter()
    root = Path(tempfile.gettempdir()).resolve()
    parent = Path(tempfile.mkdtemp(prefix="write-path-", dir=root))
    owner = identity(parent, root)
    runs, elapsed = {}, {}
    matcher_calls = 0
    try:
        for tag in ("a", "b"):
            for direction, names in (("forward", CASES), ("reverse", CASES[::-1])):
                key = tag+"_"+direction
                before = perf_counter()
                runs[key], count = replay(parent, tag, names, fixture, writer)
                elapsed[key] = round(perf_counter()-before, 3)
                matcher_calls += count
    finally:
        require(identity(parent, root) == owner, "changed temporary parent")
        parent.rmdir()
    order.prior.check(tree, TIP)
    contrasts = {key: comparison(runs[left], runs[right]) for key, left, right in (
        ("order_a", "a_forward", "a_reverse"), ("order_b", "b_forward", "b_reverse"),
        ("path_forward", "a_forward", "b_forward"), ("path_reverse", "a_reverse", "b_reverse"))}
    control = logs["forward"]["receipts"][CASES[1]][1]
    stable = sum(all(rows[CASES[1]][1][k] == control[k] for k in ("name", "payload"))
                 for rows in runs.values())
    return dict(tip=TIP, logs=hashes, cases=len(CASES), roster_sha256=order.digest(CASES),
                successes=sum(map(len, runs.values())), matcher_calls=matcher_calls,
                readbacks=sum(len(v) for rows in runs.values() for v in rows.values()),
                relative_matches_saved=stable, comparisons=contrasts, run_seconds=elapsed,
                seconds=round(perf_counter()-start, 3))


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 2 or sys.argv[2:] == ["--replicate"], "expected saved log directory")
        with open(os.devnull, "w") as sink, redirect_stdout(sink):
            report = run(Path(sys.argv[1]), replicate=len(sys.argv) == 3)
    except Exception as exc:
        print(json.dumps(dict(verdict="failed", failure=type(exc).__name__)))
        sys.exit(1)
    print(json.dumps(dict(verdict="observed", **report), sort_keys=True, indent=2))
