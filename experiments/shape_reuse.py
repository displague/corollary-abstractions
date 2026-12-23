"""Bounded shadow of shape-string reuse. No production substitution or gate verdict."""
from contextlib import nullcontext
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments import write_batch as batch
from experiments import write_order_shadow as order

ROOT = batch.ROOT
MATCH = batch.profile.matcher
METHOD = "test_write_stage.ValidationAndDeltaTests.test_every_matcher_summary_key_is_gated"
ORDER_PIN = "b63f13f6b493d994cd757f950f37db4188d3c7c6ad413db28b304956b2baa075"
STREAM_PIN = "833ce086a495c895ac06fbef927d3ddfaa5915dd30e3f4c00fa3966f58d9bf6c"
FIXTURE_PATHS = ("scripts", "data", "prover", "schema", "tests/test_write_stage.py")


def alpha_key(tree):
    """Preserve recurrence and child order while removing only slot spellings."""
    indices = {}

    def visit(node):
        kind, head = node[:2]
        if kind == "slot":
            return kind, indices.setdefault(head, len(indices))
        if kind == "num":
            return kind, type(head), repr(head)
        return kind, head, tuple(visit(child) for child in node[2])

    return visit(tree)


class ShapeStrings:
    """Single-load table for the fixed matcher implementation under test."""
    def __init__(self):
        self.original = MATCH.skeleton
        self.values = {}
        self.hits = self.misses = 0

    def __call__(self, node, slot_class=None, commutative_calls=None):
        if slot_class is not None or commutative_calls is not None:
            return self.original(node, slot_class, commutative_calls)
        settings = (frozenset(MATCH.SYMMETRIC_RELATIONS), frozenset(MATCH.COMMUTATIVE),
                    frozenset(MATCH.COMMUTATIVE_CALL_HEADS), MATCH.SHAPE_ARRANGEMENT_BUDGET)
        key = settings, alpha_key(node)
        if key in self.values:
            self.hits += 1
            return self.values[key]
        self.misses += 1
        value = self.original(node)
        self.values[key] = value
        return value


class ArrangementBlocks:
    """Visit the very same candidates using one invariant partition per node."""
    def __init__(self):
        self.calls = 0

    def __call__(self, node, commutative_calls):
        self.calls += 1
        kind, head = node[:2]
        if kind in {"num", "slot"}:
            return [node]
        args = node[2]
        combinations = product(*(self(child, commutative_calls) for child in args))
        if kind == "rel":
            symmetric = (head in MATCH.SYMMETRIC_RELATIONS
                         and MATCH.shape_key(args[0]) == MATCH.shape_key(args[1]))
            out = []
            for combo in combinations:
                out.append((kind, head, combo))
                if symmetric:
                    out.append((kind, head, (combo[1], combo[0])))
            return out
        if not MATCH._is_commutative(kind, head, commutative_calls) or len(args) <= 1:
            return [(kind, head, combo) for combo in combinations]
        ranges, start = [], 0
        for block in MATCH._tie_blocks(args):
            end = start + len(block)
            ranges.append((start, end))
            start = end
        out = []
        for combo in combinations:
            for choice in product(*(permutations(combo[start:end]) for start, end in ranges)):
                out.append((kind, head, tuple(child for block in choice for child in block)))
        return out


def reference(receipts):
    order_raw = (receipts / "orderwrite-forward.json").read_bytes()
    stream = (receipts / "suite.err").read_bytes()
    if sha256(order_raw).hexdigest() != ORDER_PIN or sha256(stream).hexdigest() != STREAM_PIN:
        raise ValueError("Unexpected retained evidence")
    log = json.loads(order_raw)
    order.validate(log, "forward")
    if METHOD not in log["rows"] or log["trace"][METHOD] != ["load", "report"]:
        raise ValueError("Reference case absent")
    text = stream.decode("utf-8").replace("\r\n", "\n")
    if len(re.findall(r"\(" + re.escape(METHOD) + r"\)\n.*? \.\.\. ok$", text, re.M)) != 1:
        raise ValueError("Reference outcome absent")
    return log["report_hashes"][METHOD][0]


def fixture_revision():
    """Verify the inputs of the historical test, permitting new probe files."""
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=ROOT)

    git("diff", "--exit-code", "--quiet", order.prior.SETTINGS_TIP, "--", *FIXTURE_PATHS)
    if git("status", "--porcelain", "--untracked-files=all", "--", *FIXTURE_PATHS):
        raise ValueError("Local changes affect the real WRITE fixture")
    return git("rev-parse", "--short", "HEAD").decode().strip()


def measure(mode):
    sys.path.insert(0, str(ROOT / "tests"))
    writer = batch.profile.writer
    import test_write_stage as fixture
    if fixture.accept_write is not writer.accept_write:
        raise ValueError("Wrong imported fixture")
    cache = ShapeStrings()
    blocks = ArrangementBlocks()
    rows, reports, load_seconds = [], [], []

    def load(data_dir):
        context = {"ordinary": nullcontext(),
                   "cached": patch.object(MATCH, "skeleton", cache),
                   "blocks": patch.object(MATCH, "_shape_arrangements", blocks)}[mode]
        start = perf_counter()
        with context:
            pair = MATCH.load_nodes(data_dir)
        load_seconds.append(perf_counter() - start)
        rows.append(pair)
        return pair

    def report(nodes, problems):
        if len(rows) != 1 or rows[0][0] is not nodes or rows[0][1] is not problems:
            raise ValueError("Wrong report inputs")
        result = MATCH.build_report(nodes, problems)
        reports.append(batch.fingerprint(result))
        return result

    suite = unittest.defaultTestLoader.loadTestsFromName(METHOD)
    if [test.id() for test in order.cases(suite)] != [METHOD]:
        raise ValueError("Unexpected case")
    result = order.prior.Results()
    start = perf_counter()
    with patch.object(writer, "match_signatures", SimpleNamespace(load_nodes=load, build_report=report)):
        suite.run(result)
    elapsed = perf_counter() - start
    if (not result.wasSuccessful() or result.skipped or result.rows != [METHOD]
            or len(rows) != 1 or len(reports) != 1):
        raise ValueError((result.errors, result.failures, result.rows))
    if mode == "cached" and cache.hits + cache.misses != len(rows[0][0]):
        raise ValueError("Incomplete untyped shape coverage")
    measurement = dict(test=METHOD, outcome="ok", nodes=len(rows[0][0]),
                         problems=len(rows[0][1]), reports=reports,
                         load_s=round(load_seconds[0], 6), test_s=round(elapsed, 6),
                         hits=cache.hits, misses=cache.misses)
    if mode == "blocks":
        if not blocks.calls:
            raise ValueError("No arrangement visits")
        measurement["arrangement_visits"] = blocks.calls
    return rows[0], measurement


def run(receipts, mode="cached"):
    tip = fixture_revision()
    expected = reference(receipts)
    ordinary_rows, ordinary = measure("ordinary")
    print("ordinary completed", ordinary["test_s"], file=sys.stderr, flush=True)
    shadow_rows, shadow = measure(mode)
    if (fixture_revision() != tip or ordinary_rows != shadow_rows or ordinary["reports"] != [expected]
            or shadow["reports"] != [expected]):
        raise ValueError("Shape reuse changed matcher evidence")
    return dict(tip=tip, retained_report=expected, ordinary=ordinary, **{mode: shadow})


if __name__ == "__main__":
    if sys.argv[2:] not in ([], ["--blocks"]):
        raise SystemExit("usage: python -m experiments.shape_reuse RECEIPTS [--blocks]")
    print(json.dumps(run(Path(sys.argv[1]), "blocks" if sys.argv[2:] else "cached"), indent=2))
