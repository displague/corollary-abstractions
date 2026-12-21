"""Standalone timings of one complete real WRITE test. No gate changes."""
from __future__ import annotations

from collections import defaultdict
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from time import perf_counter
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tests import test_write_stage as fixture  # noqa: E402
import write_stage as writer  # noqa: E402

matcher = writer.match_signatures
METHOD = "test_every_pipeline_stage_is_recorded_in_order"
# Ordinary Windows receipt at bfb12c3. The earlier scripts and matching
# reference remain reproducible at c693aa9. See docs/WRITER-PROFILE.md.
REFERENCE_SHA256 = "ba222cb016c4c23ff67cda5a0530012121dc341320995df968f95a451d147071"


class CapturedCorpus:
    """Supply load_nodes with exactly the parser input just compared."""

    def __init__(self, path, text):
        self.parent = path.parent
        self.text = text

    def glob(self, pattern):
        if pattern != "*/nodes.json":
            raise ValueError("matcher input changed")
        return [self]

    def read_text(self, *, encoding):
        if encoding != "utf-8":
            raise ValueError("matcher encoding changed")
        return self.text


def paired_loader(stats):
    """Fresh for each delta. Only the first load can populate the table."""
    prior = {}
    passes = 0

    def load(data_dir):
        nonlocal passes
        passes += 1
        if passes > 2:
            raise ValueError("expected only a before and after load")
        nodes, problems = [], []
        for path in sorted(data_dir.glob("*/nodes.json")):
            key = path.relative_to(data_dir).as_posix()
            text = path.read_text(encoding="utf-8")
            old = prior.get(key)
            if old is not None and old[0] == text:
                parsed, issues = old[1]
                stats["reused"] += 1
            else:
                parsed, issues = matcher.load_nodes(CapturedCorpus(path, text))
                stats["parsed"] += 1
                if passes == 1:
                    prior[key] = (text, (parsed, issues))
            nodes.extend(parsed)
            problems.extend(issues)
        return nodes, problems

    return load


def timed(samples, label, function):
    def run(*args, **kwargs):
        start = perf_counter()
        value = function(*args, **kwargs)
        samples[label].append(round(perf_counter() - start, 6))
        return value
    return run


def measure(shadow):
    samples = defaultdict(list)
    stats = {"parsed": 0, "reused": 0}
    receipts = []
    delta = writer._measure_matcher_delta
    write = writer._write_receipt_atomic

    def matcher_delta(*args):
        load = paired_loader(stats) if shadow else matcher.load_nodes
        hooks = SimpleNamespace(
            load_nodes=timed(samples, "load", load),
            build_report=timed(samples, "report", matcher.build_report))
        with patch.object(writer, "match_signatures", hooks):
            return delta(*args)

    def receipt(directory, expected, name, payload):
        write(directory, expected, name, payload)
        saved = (directory / name).read_bytes()
        if saved != payload:
            raise ValueError("wrong receipt on disk")
        receipts.append(saved)

    case = fixture.AcceptedCandidateTests(METHOD)
    result = unittest.TestResult()
    with ExitStack() as stack:
        for module, label in ((fixture, "fixture_copy"), (writer, "scratch_copy")):
            files = stack.enter_context(patch.object(module, "shutil", wraps=shutil))
            files.copytree.side_effect = timed(samples, label, shutil.copytree)
        stack.enter_context(patch.object(fixture, "working_tree_digest", timed(
            samples, "class_digest", fixture.working_tree_digest)))
        for name in ("working_tree_digest", "_corpus_snapshot", "_atomic_write_text",
                     "_check_correspondence", "_validate", "_check_unowned",
                     "_measure_matcher_delta", "_write_receipt_atomic"):
            original = {"_measure_matcher_delta": matcher_delta,
                        "_write_receipt_atomic": receipt}.get(name, getattr(writer, name))
            stack.enter_context(patch.object(writer, name, timed(samples, name, original)))
        start = perf_counter()
        unittest.TestSuite([case]).run(result)
        total = perf_counter() - start

    if (result.testsRun != 1 or result.skipped or result.expectedFailures
            or not result.wasSuccessful()):
        raise RuntimeError((result.errors, result.failures, result.skipped))
    expected = {"class_digest": 2, "fixture_copy": 4, "scratch_copy": 4,
                "working_tree_digest": 3, "_corpus_snapshot": 2, "_atomic_write_text": 1,
                "_check_correspondence": 1, "_check_unowned": 1, "_validate": 1,
                "_measure_matcher_delta": 1, "load": 2, "report": 2, "_write_receipt_atomic": 1}
    if {k: len(v) for k, v in samples.items()} != expected:
        raise ValueError(f"unexpected stage counts {samples}")
    saved, = receipts
    payload = json.loads(saved)
    if (payload["outcome"] != writer.STAGED_CANDIDATE or payload["approval_granted"]
            or not payload["working_tree_integrity"]["byte_identical"]
            or payload["matcher_delta"]["delta"] != fixture.EXPECTED_DELTA):
        raise ValueError("unexpected stage result")
    return {"seconds": round(total, 6), "timings": dict(samples),
            "corpora": stats if shadow else None, "receipt_sha256": sha256(saved).hexdigest(),
            "matcher_delta": payload["matcher_delta"]}, saved


def combined():
    """One opt-in replay against the saved receipt, with no new baseline."""
    from experiments import shape_probe

    if shape_probe.match is not matcher:
        raise RuntimeError("shape probe and writer imported different matchers")
    calls = 0

    def search(*args, **kwargs):
        nonlocal calls
        calls += 1
        return shape_probe.shadow(*args, **kwargs)

    with patch.object(matcher, "shape_resort", search):
        result, saved = measure(True)
    if sha256(saved).hexdigest() != REFERENCE_SHA256:
        raise ValueError("combined receipt differs from the ordinary Windows reference")
    if calls != 12778 or result["corpora"] != {"parsed": 28, "reused": 27}:
        raise ValueError(f"unexpected combined counts: {calls}, {result['corpora']}")
    return dict(result, shape_searches=calls)


def arrangement_census():
    """Count candidate orderings without constructing or rendering them."""
    selected = defaultdict(int)
    maximum = 0
    for path in sorted((ROOT / "data").glob("*/nodes.json")):
        corpus = json.loads(path.read_text(encoding="utf-8"))
        for item in corpus["statement_nodes"]:
            template = item["structural_signature"]["anonymized_template"]
            tree = matcher.canonicalize(matcher.Parser(matcher.tokenize(template)).parse())
            count = matcher._arrangement_count(tree, matcher.COMMUTATIVE_CALL_HEADS)
            selected["nodes"] += 1
            if count > matcher.SHAPE_ARRANGEMENT_BUDGET:
                selected["over_budget"] += 1
                continue
            selected["arrangements"] += count
            maximum = max(maximum, count)
            if count >= 1024:
                selected["heavy_nodes"] += 1
                selected["heavy_arrangements"] += count
            if path.parent.name == "lean_workbook":
                selected["workbook_arrangements"] += count
    return dict(selected, max_in_budget=maximum)


def main():
    if sys.argv[1:] == ["--census"]:
        print(json.dumps(arrangement_census()))
        return
    if sys.argv[1:] == ["--combined"]:
        print(json.dumps({"combined": combined()}))
        return
    if sys.argv[1:]:
        raise SystemExit("usage: writer_profile.py [--census | --combined]")
    baseline, original = measure(False)
    print(json.dumps({"baseline": baseline}), flush=True)
    shadow, replay = measure(True)
    if original != replay:
        raise ValueError("receipts differ")
    print(json.dumps({"shadow": shadow}), flush=True)


if __name__ == "__main__":
    main()
