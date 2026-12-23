"""Instrument a fresh, serial staging replay. Run by path from the ADR 0165 checkout."""
from collections import Counter
from contextlib import ExitStack, redirect_stdout
from functools import wraps
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

TIP = "591f721e043893a0d9cc7a7b31165debcfd13954"


class Clock:
    """Subtract nested instrumented intervals from their immediate parent."""
    def __init__(self):
        self.nested = []
        self.calls = Counter()
        self.times = Counter()

    def wrap(self, name, fn):
        @wraps(fn)
        def measured(*args, **kwargs):
            self.calls[name] += 1
            self.nested.append(0)
            start = perf_counter_ns()
            try:
                return fn(*args, **kwargs)
            finally:
                elapsed = perf_counter_ns() - start
                self.times[name] += elapsed - self.nested.pop()
                if self.nested:
                    self.nested[-1] += elapsed
        return measured


def native_module():
    path = Path(__file__).with_name("native_shapes.py")
    spec = spec_from_file_location("experiments.native_shapes", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_against(order, reference, actual):
    """Compare two forward runs, including every event except known path-derived bytes."""
    for row in (reference, actual):
        order.validate(row, "forward")
        # validate enforces the single rollback failure and all other readbacks.
        order.require(row["receipt_calls"] == 135, "Incomplete receipt roster")
    for field in ("tip", "checkout_sha256", "rows", "trace", "report_hashes", "calls"):
        order.require(reference[field] == actual[field], "Changed " + field)
    from experiments.write_path_probe import CASES
    changed = []
    for key in actual["rows"]:
        first, second = reference["receipts"][key], actual["receipts"][key]
        for i, (before, after) in enumerate(zip(first, second, strict=True)):
            if before == after:
                continue
            fields = {k for k in before if before[k] != after[k]}
            order.require(key in CASES and i == 0 and fields == {"name", "payload", "readback"},
                          "Unexpected receipt change")
            changed.append(key)
    order.require(sorted(changed) == sorted(CASES), "Changed path contrast")
    return changed


def profile(logs):
    tree = Path.cwd().resolve()
    if tree == Path(__file__).resolve().parents[1]:
        raise ValueError("Use a separate clean checkout")
    sys.path[:1] = [str(tree), str(tree / "tests"), str(tree / "scripts")]
    from experiments import write_order_shadow as order
    order.prior.check(tree, TIP)
    order.require(Path(order.__file__).resolve() == tree / "experiments/write_order_shadow.py",
                  "Wrong shadow checkout")
    raw = (logs / "orderwrite-forward.json").read_bytes()
    reference = json.loads(raw)
    import test_write_stage as fixture
    import write_stage as writer
    native = native_module()
    order.require(writer.match_signatures is native.match, "Different matcher instance")
    clock = Clock()

    class Observed(order.Observations):
        def __init__(self, batch):
            super().__init__(batch)
            self.parser.load = clock.wrap("load", self.parser.load)
            self.report = clock.wrap("report", self.report)

    actual = dict(tip=TIP, order="forward", verdict="failed")
    binary = sha256(native.EXE.read_bytes()).hexdigest()
    with ExitStack() as stack:
        enter = stack.enter_context
        enter(patch.object(order.prior, "SETTINGS_TIP", TIP))
        order.validate(reference, "forward")
        order.require(reference["checkout_sha256"] == sha256(os.fsencode(tree)).hexdigest(),
                      "Use the same validation checkout")
        worker = enter(native.NativeSearch())
        enter(patch.object(native.match, "shape_resort", worker))
        enter(patch.object(order, "Observations", Observed))
        for owner, name, label in (
            (fixture.MiniRepo, "__init__", "fixture"),
            (fixture.MiniRepo, "close", "fixture_cleanup"),
            (fixture, "working_tree_digest", "fixture_digest"),
            (writer, "working_tree_digest", "writer_digest"),
            (writer, "working_tree_file_digests", "files"),
            (writer, "_scratch_checkout", "scratch_copy"),
            (writer, "_validate_data", "validation"),
            (writer, "_corpus_snapshot", "snapshot"),
        ):
            enter(patch.object(owner, name, clock.wrap(label, getattr(owner, name))))
        with open(os.devnull, "w") as sink, redirect_stdout(sink):
            order.replay(actual)
        actual["verdict"] = "passed"
        changed = check_against(order, reference, actual)
        order.require(worker.sent > 0 and clock.calls["load"] == clock.calls["report"] == 117
                      and clock.calls["fixture"] == clock.calls["fixture_cleanup"] == 103
                      and clock.calls["validation"] > 0 and not clock.nested, "Incomplete profile")
    order.require(binary == sha256(native.EXE.read_bytes()).hexdigest(), "Worker changed")
    return dict(driver="native shapes in GuardedWorker", baseline_sha256=sha256(raw).hexdigest(),
                binary_sha256=binary, native_calls=worker.sent, above=worker.above,
                single=worker.single, changed=changed, calls=clock.calls, ns=clock.times,
                actual=actual)


if __name__ == "__main__":
    print(json.dumps(profile(Path(sys.argv[1]).resolve()), indent=2, allow_nan=False))
