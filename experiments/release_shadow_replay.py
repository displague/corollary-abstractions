"""Bounded measurement against retained private v0.26 evidence. No full mode."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
import time
import unittest

if __package__:
    from . import release_shadow as shadow
else:
    import release_shadow as shadow

ORDERED = shadow.CHECKS
BOTH = tuple(sorted(ORDERED + shadow.READERS))
GROUPS = {"checks": ORDERED, "readers": shadow.READERS, "serial": BOTH}
MODES = {"serial": ("serial",), "parallel": ("checks", "readers"), "focused": ("checks",)}


def peak_mib():
    if os.name == "nt":
        import ctypes
        # PROCESS_MEMORY_COUNTERS starts with two DWORDs followed by eight SIZE_T fields.
        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_uint32), ("faults", ctypes.c_uint32),
                        ("sizes", ctypes.c_size_t * 8)]
        data = Counters()
        data.cb = ctypes.sizeof(data)
        kernel = ctypes.windll.kernel32
        if not kernel.K32GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(data), data.cb):
            raise ctypes.WinError()
        return round(data.sizes[0] / 2**20, 1)
    import resource
    scale = 2**20 if sys.platform == "darwin" else 1024
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / scale, 1)


class TimedResult(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.rows = {}
        self.test_seconds = 0

    def startTest(self, test):
        super().startTest(test)
        if test.id() in self.rows:
            raise ValueError("Duplicate test")
        self.started = time.perf_counter()

    def stopTest(self, test):
        self.test_seconds += time.perf_counter() - self.started
        super().stopTest(test)

    def addSuccess(self, test):
        self.rows[test.id()] = "ok"

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self.rows[test.id()] = f"skipped {reason!r}"


def worker(group):
    # Use the same bare module IDs as discover -s tests. No files in the
    # retained checkout are used for interprocess communication.
    sys.path[:1] = [str(Path.cwd() / "tests"), str(Path.cwd())]
    children = 0

    def audit(event, args):
        nonlocal children
        if event == "subprocess.Popen":
            children += 1

    sys.addaudithook(audit)
    rows, modules = {}, {}
    for target in GROUPS[group]:
        start = time.perf_counter()
        suite = unittest.defaultTestLoader.loadTestsFromName(target)
        count = suite.countTestCases()
        loaded = time.perf_counter()
        result = TimedResult()
        suite.run(result)
        elapsed = time.perf_counter() - loaded
        if (not count or not result.wasSuccessful() or count != result.testsRun
                or count != len(result.rows) or rows.keys() & result.rows.keys()):
            raise RuntimeError("Worker failed or omitted checks")
        rows.update(result.rows)
        modules[target.split(".")[0]] = [
            round(1000 * seconds, 2) for seconds in
            (loaded - start, result.test_seconds, elapsed - result.test_seconds)
        ]
    return dict(rows=rows, modules=modules, cpu_s=round(time.process_time(), 3),
                peak_mib=peak_mib(), subprocess_calls=children)


def clean_checkout(tree):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=tree,
                                       stderr=subprocess.PIPE, timeout=20).strip()

    if (git("rev-parse", "HEAD").decode() != shadow.TIPS[2]
            or git("rev-parse", "--is-shallow-repository") != b"false"
            or git("status", "--porcelain", "--untracked-files=all")):
        raise ValueError("Need the clean, full-history run 3 checkout")
    if os.environ.get("COROLLARY_WORDNET"):
        raise ValueError("Use the checkout archive without an override")
    manifest = json.loads((tree / "data_sources/manifest.json").read_bytes())
    archive = next(x for x in manifest["sources"] if x["id"] == "wordnet-2025-json")
    pins = {tree / manifest["archive_dir"] / archive["filename"]: archive["sha256"]}
    notes = (tree / "docs/RELEASE-v0.26.0.md").read_text(encoding="utf-8")
    for rel in shadow.WEIGHTS:
        hashes = re.findall(r"^\| " + re.escape(f"`{Path(rel).name}`")
                            + r".*?([0-9a-f]{64})", notes, re.M)
        if len(hashes) != 1:
            raise ValueError("Default weight pin missing or ambiguous")
        pins[tree / rel] = hashes[0]
    for source, expected in pins.items():
        if source.is_symlink() or sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError("Unverified external input")


def run_group(tree, group):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
               GIT_OPTIONAL_LOCKS="0")
    env.pop("PYTHONPATH", None)
    proc = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(Path(__file__).resolve()), "--worker", group],
        cwd=tree, env=env, capture_output=True, timeout=90,
    )
    if proc.returncode:
        raise RuntimeError(f"{group} worker failed. Require full verification.")
    return json.loads(proc.stdout)


def trial(tree, mode, reference):
    groups = MODES[mode]
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=len(groups)) as pool:
        jobs = [pool.submit(run_group, tree, key) for key in groups]
        results = [f.result() for f in jobs]
    elapsed = time.perf_counter() - start
    rows, modules = {}, {}
    for key, result in zip(groups, results):
        shadow.require_match(reference, GROUPS[key], result["rows"])
        if rows.keys() & result["rows"].keys():
            raise ValueError("Repeated test across workers")
        rows.update(result["rows"])
        modules.update(result["modules"])
    targets = ORDERED if mode == "focused" else BOTH
    expected = shadow.projection(reference, targets)
    if rows != expected:
        raise ValueError("Incomplete worker union")
    return {
        "wall_s": round(elapsed, 3),
        "worker_cpu_s": round(sum(r["cpu_s"] for r in results), 3),
        "peak_mib_by_worker": [r["peak_mib"] for r in results],
        "subprocess_calls": sum(r["subprocess_calls"] for r in results),
        "modules": modules,
    }


def measure(tree, reference):
    rows = {mode: [] for mode in MODES}
    modes = list(MODES)
    for shift in range(3):
        for mode in modes[shift:] + modes[:shift]:
            clean_checkout(tree)
            rows[mode].append(trial(tree, mode, reference))
            clean_checkout(tree)
            print(mode, rows[mode][-1]["wall_s"], flush=True)
    for mode, samples in rows.items():
        modules = [r.pop("modules") for r in samples]
        targets = ORDERED if mode == "focused" else BOTH
        subset = shadow.projection(reference, targets)
        yield mode, dict(
            matched=len(subset), omitted=len(reference) - len(subset),
            skipped=sum(v != "ok" for v in subset.values()),
            id_status_sha256=shadow.outcomes_digest(subset),
            samples=samples, median_s=median(r["wall_s"] for r in samples),
            worst_s=max(r["wall_s"] for r in samples),
            median_module_ms={
                key: [median(m[key][i] for m in modules) for i in range(3)]
                for key in sorted(modules[0])
            },
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--worker", choices=GROUPS, help=argparse.SUPPRESS)
    ap.add_argument("--receipts", type=Path, help="private parent of v026-run-* directories")
    ap.add_argument("--tree", type=Path, help="clean checkout of run 3")
    ap.add_argument("--out", type=Path, help="new compact JSON file, never a raw stream")
    args = ap.parse_args()
    if args.worker:
        with contextlib.redirect_stdout(io.StringIO()):
            result = worker(args.worker)
        print(json.dumps(result))
        return
    if not args.receipts or not args.tree or not args.out or args.out.exists():
        ap.error("Specify --receipts, --tree and a fresh --out path")
    if args.out.resolve().is_relative_to(args.tree.resolve()):
        ap.error("Keep the output outside the retained checkout")
    start = time.perf_counter()
    logs = [shadow.evidence(args.receipts, i) for i in range(3)]
    reference = logs[2][0]
    history = {
        tip[:7]: dict(shadow.compare_history(reference, rows, errors), seconds=seconds)
        for tip, (rows, errors, seconds) in zip(shadow.TIPS, logs)
    }
    report = {
        "tip": shadow.TIPS[2], "python": platform.python_version(),
        "os": platform.system(), "release_authorized": False,
        "history": history, "module_columns_ms": ["load", "methods", "fixture_and_overhead"],
        "modes": dict(measure(args.tree.resolve(), reference)),
        "elapsed_s": round(time.perf_counter() - start, 3),
    }
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
