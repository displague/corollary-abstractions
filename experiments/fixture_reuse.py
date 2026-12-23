"""Opt-in complete-load reuse shadow of four genuine isolated WRITE methods."""
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from time import perf_counter, process_time
import unittest
from unittest.mock import patch

from experiments import shape_reuse as shape
from experiments import write_batch as batch
from experiments import write_order_shadow as order

ROOT = batch.ROOT
MATCH = batch.profile.matcher
METHODS = (
    shape.METHOD,
    "test_write_stage.ValidationAndDeltaTests.test_wrong_matcher_delta_is_refused_though_everything_else_passes",
    "test_write_stage.RegenerationConfinementTests.test_seed_writing_malformed_json_is_refused_with_a_receipt",
    order.ROLLBACK,
)
REVERSE_PIN = "0dcdccbf722d86a95867ca4da9d38babbb485ae7a3089bfde81f916e97a67061"


class CapturedPath:
    def __init__(self, path, directory):
        self.path = path
        self.parent = path.parent
        self.relative = path.relative_to(directory.root)
        self.text = path.read_text(encoding="utf-8")

    def __lt__(self, other):
        return self.path < other.path

    def relative_to(self, directory):
        return self.relative

    def read_text(self, *, encoding):
        if encoding != "utf-8":
            raise ValueError("Unexpected matcher encoding")
        return self.text


class CapturedDirectory:
    def __init__(self, root):
        self.root = root
        self.paths = [CapturedPath(path, self) for path in sorted(root.glob("*/nodes.json"))]
        self.key = tuple((path.relative.as_posix(), path.text) for path in self.paths)

    def glob(self, pattern):
        if pattern != "*/nodes.json":
            raise ValueError("Unexpected matcher glob")
        return self.paths


class WholeWorker(batch.GuardedWorker):
    """Two complete snapshots over the existing guarded per-corpus worker."""
    def __init__(self):
        super().__init__()
        # List of exact keys, no text hash needed. Keep at most two versions.
        self.whole = []
        self.whole_calls = Counter()
        self.current = None
        self.origin = None
        self.event = None

    def clear(self):
        self.whole.clear()
        self.previous = {}

    def load(self, data_dir):
        self.origin = None
        current = self._bindings()
        if (self._limits() != self.limits or len(current) != len(self.bindings)
                or any(a is not b for a, b in zip(current, self.bindings))):
            self.clear()
            self.event = "fallback"
            self.whole_calls[self.event] += 1
            return super().load(data_dir)
        settings = tuple(getattr(MATCH, key) for key in self.settings)
        if settings != self.snapshot:
            self.clear()
        try:
            captured = CapturedDirectory(data_dir)
        except (OSError, UnicodeError):
            # Preserve the ordinary parse/read exception ordering even if the
            # eager capture encountered a later corpus's read problem first.
            self.clear()
            self.event = "read fallback"
            self.whole_calls[self.event] += 1
            return MATCH.load_nodes(data_dir)
        for index, (key, pair, origin) in enumerate(self.whole):
            if key == captured.key:
                self.whole.append(self.whole.pop(index))
                self.origin = origin
                self.event = "hit"
                self.whole_calls[self.event] += 1
                return deepcopy(pair)
        self.event = "miss"
        self.whole_calls[self.event] += 1
        try:
            pair = super().load(captured)
        except Exception:
            self.clear()
            raise
        self.whole.append((captured.key, pair, self.current))
        if len(self.whole) > 2:
            self.whole.pop(0)
        return deepcopy(pair)


class Ordinary:
    def __init__(self):
        self.calls = Counter()

    def load(self, directory):
        self.calls["full_loads"] += 1
        return MATCH.load_nodes(directory)


class Observation(order.Observations):
    def __init__(self, mode):
        super().__init__(batch)
        self.parser = {"guarded": batch.GuardedWorker, "whole": WholeWorker,
                       "ordinary": Ordinary}[mode]()
        self.samples = []

    def load_nodes(self, directory):
        self.parser.current = self.current
        start = perf_counter()
        pair = super().load_nodes(directory)
        elapsed = perf_counter() - start
        self.samples.append(dict(method=self.current, load_s=round(elapsed, 6),
                                 nodes=len(pair[0]), problems=len(pair[1]),
                                 parsed_sha256=batch.fingerprint(([asdict(n) for n in pair[0]], pair[1])),
                                 event=getattr(self.parser, "event", None),
                                 origin=getattr(self.parser, "origin", None)))
        print(f"{self.current}: {elapsed:.3f}s", file=sys.stderr, flush=True)
        return pair


def reference(receipts):
    shape.reference(receipts)  # full stream pin + forward log + direct summary
    stream = (receipts / "suite.err").read_text(encoding="utf-8")
    forward = json.loads((receipts / "orderwrite-forward.json").read_bytes())
    reverse_raw = (receipts / "orderwrite-reverse.json").read_bytes()
    if sha256(reverse_raw).hexdigest() != REVERSE_PIN:
        raise ValueError("Unexpected reverse log")
    reverse = json.loads(reverse_raw)
    order.validate(reverse, "reverse")
    projection = {}
    for name in METHODS:
        if len(re.findall(r"\(" + re.escape(name) + r"\)\n.*? \.\.\. ok$", stream, re.M)) != 1:
            raise ValueError("Missing full outcome: " + name)
        for key in ("trace", "report_hashes", "receipts"):
            if forward[key][name] != reverse[key][name]:
                raise ValueError("Reference arms disagree")
            projection.setdefault(key, {})[name] = forward[key][name]
    return projection


def measure(mode, expected):
    sys.path.insert(0, str(ROOT / "tests"))
    import test_write_stage as fixture
    writer = batch.profile.writer
    if fixture.accept_write is not writer.accept_write:
        raise ValueError("Wrong fixture imports")
    result = Observation(mode)
    tests = unittest.defaultTestLoader.loadTestsFromNames(METHODS)
    if tuple(test.id() for test in order.cases(tests)) != METHODS:
        raise ValueError("Wrong method roster")
    real_digest = fixture.working_tree_digest
    class_digests = []

    def digest(root):
        value = real_digest(root)
        if root.resolve() == ROOT:
            class_digests.append(value)
        return value

    receipt = partial(result.observe, writer._write_receipt_atomic, False)
    cpu, start, initial = process_time(), perf_counter(), batch.io_bytes()
    with (patch.object(writer, "match_signatures", result),
          patch.object(writer, "_measure_matcher_delta", result.measure_delta),
          patch.object(writer, "_write_receipt_atomic", receipt),
          patch.object(fixture, "patch", result.fixture_patch),
          patch.object(fixture, "working_tree_digest", digest)):
        tests.run(result)
    elapsed, cpu_elapsed, final = perf_counter()-start, process_time()-cpu, batch.io_bytes()
    projection = {key: getattr(result, key) for key in expected}
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures
            or tuple(result.rows) != METHODS or result.testsRun != len(METHODS)
            or projection != expected or result.loads != result.reports or result.loads != 7
            or result.deltas != 3 or len(class_digests) != 6 or len(set(class_digests)) != 1):
        raise ValueError((result.errors, result.failures, result.rows, result.trace,
                          result.report_hashes, result.receipts, len(class_digests)))
    return dict(mode=mode, verdict="matched", tests=result.rows, **projection,
                loads=result.samples, class_digest_checks=len(class_digests),
                calls=dict(result.parser.calls), whole_calls=dict(getattr(result.parser, "whole_calls", {})),
                elapsed_s=round(elapsed, 6), cpu_s=round(cpu_elapsed, 6),
                total_load_s=round(sum(sample["load_s"] for sample in result.samples), 6),
                peak_mib=batch.peak_mib(), read_write_bytes=[b-a for a, b in zip(initial, final)] if initial else None)


def run(receipts, mode):
    tip = shape.fixture_revision()
    expected = reference(receipts)
    arm = measure(mode, expected)
    if shape.fixture_revision() != tip:
        raise ValueError("Fixture revision changed")
    return dict(tip=tip, full_stream_sha256=shape.STREAM_PIN, forward_sha256=shape.ORDER_PIN,
                reverse_sha256=REVERSE_PIN, **arm)


def compare(guarded, whole):
    for key in ("tip", "tests", "trace", "report_hashes", "receipts"):
        if guarded[key] != whole[key]:
            raise ValueError("Different " + key)
    projection = lambda arm: [(row["method"], row["nodes"], row["problems"], row["parsed_sha256"])
                              for row in arm["loads"]]
    if projection(guarded) != projection(whole):
        raise ValueError("Different ordered parsed nodes or problems")
    cross_method = sum(row["event"] == "hit" and row["origin"] != row["method"] for row in whole["loads"])
    return dict(cross_method_hits=cross_method,
                load_reduction=1-whole["total_load_s"]/guarded["total_load_s"],
                elapsed_reduction=1-whole["elapsed_s"]/guarded["elapsed_s"])


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[2] not in ("guarded", "whole", "ordinary"):
        raise SystemExit("usage: python -m experiments.fixture_reuse RECEIPTS guarded|whole|ordinary")
    print(json.dumps(run(Path(sys.argv[1]), sys.argv[2]), indent=2))
