"""Bounded shadow of the existing analogy tests; no release authorization."""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from time import perf_counter, process_time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = "af95758cddb836f1e73bc69d7d61af9f08523c2f"
MODULE = "test_corpus_analogy_split"
INTERVAL = 8192
PINNED_PATHS = (
    "data", "scripts", "experiments/corpus_analogy_split.py",
    "experiments/analogygen.py", "experiments/exprgen.py",
    "experiments/nearest_authored.py", "tests/test_corpus_analogy_split.py",
    "experiments/results/corpus_analogy_v07_ceilings.json", "reports/specializations.json",
)
sys.path.insert(0, str(ROOT))
from experiments.release_shadow import parse_stream


def bit_distance(left, right):
    """Exact insertion, deletion and substitution distance for strings or token tuples.

    Myers bit-vector recurrence: vertical DP differences are represented by
    positive and negative bitsets, and the high bit tracks the last cell.
    Python integers permit arbitrary-length patterns without a word-size cut.
    """
    if len(left) > len(right):
        left, right = right, left
    if not left:
        return len(right)
    masks = {}
    for index, token in enumerate(left):
        masks[token] = masks.get(token, 0) | (1 << index)
    positive = (1 << len(left)) - 1
    negative = 0
    high = 1 << (len(left) - 1)
    score = len(left)
    full = positive
    for token in right:
        equal = masks.get(token, 0)
        vertical = equal | negative
        horizontal = (((equal & positive) + positive) ^ positive) | equal
        plus = negative | ~(horizontal | positive)
        minus = positive & horizontal
        score += bool(plus & high) - bool(minus & high)
        plus = (plus << 1) | 1
        minus <<= 1
        positive = (minus | ~(vertical | plus)) & full
        negative = (plus & vertical) & full
    return score


def require(condition, error):
    if not condition:
        raise ValueError(error)


def reference_evidence(directory):
    """Use the pinned full ordinary and both guarded streams, preserving scope."""
    from experiments.fixture_reuse import REVERSE_PIN
    from experiments.shape_reuse import STREAM_PIN, ORDER_PIN
    from experiments.write_order_shadow import projection
    raw = (directory / "suite.err").read_bytes()
    done = json.loads((directory / "done.json").read_bytes())
    require(done["exit"] == 0 and done["tip"] == REFERENCE
            and done["suite.err"]["sha256"] == sha256(raw).hexdigest() == STREAM_PIN, "full stream")
    for direction, digest in (("forward", ORDER_PIN), ("reverse", REVERSE_PIN)):
        content = (directory / f"orderwrite-{direction}.json").read_bytes()
        require(sha256(content).hexdigest() == digest, f"changed {direction} stream")
    rows, errors, seconds = parse_stream(raw.decode("utf-8"))
    write = {k: v for k, v in rows.items() if k.startswith("test_write_stage.")}
    target = {k: v for k, v in rows.items() if k.startswith(MODULE + ".")}
    guarded = projection(directory)
    forward = json.loads((directory / "orderwrite-forward.json").read_bytes())
    require(errors == 0 and len(rows) == 4362 and len(write) == 103 and seconds == 11777.6
            and sum(v == "ok" for v in rows.values()) == 4357
            and sum(v.startswith("skipped ") for v in rows.values()) == 5
            and list(write) == forward["rows"] and set(write.values()) == {"ok"}
            and len(target) == 45 and set(target.values()) == {"ok"}, "coverage")
    return target, dict(full=dict(tests=len(rows), seconds=seconds,
                                  passed=sum(v == "ok" for v in rows.values()),
                                  skipped=sum(v.startswith("skipped ") for v in rows.values()),
                                  stream_sha256=sha256(raw).hexdigest()),
                        guarded_write=guarded,
                        guarded_coverage=len(write) / len(rows),
                        analogy_coverage=len(target) / len(rows),
                        remaining_ordinary_tests=len(rows)-len(write)-len(target))


def check_inputs():
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    changed = subprocess.check_output(["git", "diff", "--name-only", REFERENCE, "--",
                                       *PINNED_PATHS], cwd=ROOT, text=True)
    untracked = subprocess.check_output(["git", "ls-files", "--others", "--exclude-standard",
                                         "--", *PINNED_PATHS], cwd=ROOT, text=True)
    extras = subprocess.check_output(["git", "ls-files", "--others", "--", "data/*/nodes.json",
                                      "experiments/data"], cwd=ROOT, text=True)
    require(not changed and not untracked and not extras, "reference fixture or source differed")
    return head


class SampledDistance:
    def __init__(self, reference, ordinary=False):
        self.reference = reference
        self.ordinary = ordinary
        self.kinds = defaultdict(lambda: dict(calls=0, selected_seconds=0.0, sampled=0,
                                             sample_candidate_seconds=0.0,
                                             sample_reference_seconds=0.0))

    def __call__(self, left, right):
        kind = type(left).__name__
        # score() treats ValueError as an ordinary prediction miss. Instrumentation
        # failures must escape the scoring boundary and fail the comparison.
        if type(left) not in (str, tuple) or type(right) is not type(left):
            raise AssertionError("unexpected sequence")
        stats = self.kinds[kind]
        sample = stats["calls"] % INTERVAL == 0
        stats["calls"] += 1
        start = perf_counter()
        selected = (self.reference if self.ordinary else bit_distance)(left, right)
        elapsed = perf_counter() - start
        stats["selected_seconds"] += elapsed
        if sample:
            then = perf_counter()
            other = (bit_distance if self.ordinary else self.reference)(left, right)
            other_elapsed = perf_counter() - then
            stats["sample_reference_seconds"] += elapsed if self.ordinary else other_elapsed
            if other != selected:
                raise AssertionError("distance mismatch")
            stats["sample_candidate_seconds"] += other_elapsed if self.ordinary else elapsed
            stats["sampled"] += 1
        return selected


class TimedResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rows = {}

    def startTest(self, test):
        super().startTest(test)
        self.started = perf_counter()

    def addSuccess(self, test):
        self.rows[test.id()] = dict(status="ok", seconds=perf_counter()-self.started)
        super().addSuccess(test)


def replay(directory, ordinary=False):
    head = check_inputs()
    target, evidence = reference_evidence(directory)
    sys.path.insert(0, str(ROOT / "tests"))
    suite = unittest.defaultTestLoader.loadTestsFromName(MODULE)
    fixture = sys.modules[MODULE]
    cas = fixture.cas
    require(Path(cas.__file__).resolve() == ROOT / "experiments/corpus_analogy_split.py"
            and suite.countTestCases() == len(target), "wrong original module")
    distance = SampledDistance(cas._edit, ordinary)
    wall, cpu = perf_counter(), process_time()
    with patch.object(cas, "_edit", distance):
        result = unittest.TextTestRunner(verbosity=2, resultclass=TimedResult).run(suite)
    elapsed, cpu_elapsed = perf_counter()-wall, process_time()-cpu
    require(check_inputs() == head, "reference inputs changed during replay")
    require(result.wasSuccessful() and not result.skipped and result.testsRun == len(target)
            and list(target.items()) == [(k, v["status"]) for k, v in result.rows.items()],
            "original test outcomes differ")
    require({k: v["calls"] for k, v in distance.kinds.items()} == {"tuple": 827154, "str": 265158}
            and all(s["sampled"] == (s["calls"]+INTERVAL-1)//INTERVAL for s in distance.kinds.values()),
            "distance coverage changed")
    return dict(reference=REFERENCE, head=head, pinned_paths=PINNED_PATHS, ordinary=ordinary,
                comparison=evidence, module=dict(seconds=elapsed, cpu_seconds=cpu_elapsed,
                    timed_test_seconds=sum(v["seconds"] for v in result.rows.values()),
                    rows=result.rows), edit=dict(distance.kinds))


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]), "--ordinary" in sys.argv[2:]), indent=2))
