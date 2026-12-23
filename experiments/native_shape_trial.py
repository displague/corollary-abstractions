"""Replay ADR 0165 without replacing production matcher or changing discovery."""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter, process_time
from unittest.mock import patch

from . import native_shapes as ns
from .release_shadow_replay import peak_mib
from .shape_probe import rows

ROOT = Path(__file__).resolve().parents[1]
ARMS = ("ordinary", "native", "python")
REPORT = "af599658b2cd8e5c9df3f527ddbaa3a228c70a240c9acd7bd43d2ad49f33dc57"


def child_stats(process):
    """Peak working set and CPU through the last reply. Windows measurement host."""
    if os.name != "nt":
        return None
    import ctypes as c
    k = c.windll.kernel32
    handle = c.c_void_p(process._handle)
    # Two DWORDs then eight SIZE_T fields on both Win32 and Win64.
    class Memory(c.Structure):
        _fields_ = [("cb", c.c_uint32), ("faults", c.c_uint32), ("sizes", c.c_size_t * 8)]

    mem = Memory()
    mem.cb = c.sizeof(mem)
    times = [c.c_uint64() for _ in range(4)]
    if (not k.K32GetProcessMemoryInfo(handle, c.byref(mem), mem.cb)
            or not k.GetProcessTimes(handle, *(c.byref(t) for t in times))):
        raise c.WinError()
    return dict(peak_mib=round(mem.sizes[0] / 2**20, 2),
                cpu_s=(times[2].value + times[3].value) / 10**7)


def summarize(worker):
    return dict(sent=worker.sent, single=worker.single, above=worker.above,
                child=child_stats(worker.child))


def compare(full):
    groups = [0] * 4
    times = dict.fromkeys(ARMS, 0.)
    digest = sha256()
    total = moves = candidates = 0
    start = perf_counter()
    with ns.NativeSearch() as native:
        launch = perf_counter() - start
        methods = dict(native=native, ordinary=ns.match.shape_resort, python=ns.python_search)
        for sid, tree, count in rows():
            group = 0 if count == 1 else 1 if count < 1024 else 2 if count <= ns.LIMIT else 3
            if not full and groups[group] == 8:
                continue
            groups[group] += 1
            if count <= ns.LIMIT:
                candidates += count
            result = {}
            rotate = total % len(ARMS)
            for arm in ARMS[rotate:] + ARMS[:rotate]:
                start = perf_counter()
                winner = methods[arm](tree)
                times[arm] += perf_counter() - start
                if count > ns.LIMIT and winner is not tree:
                    raise ValueError(f"Changed budget fallback in {sid}")
                result[arm] = winner
            original = result["ordinary"]
            text = ns.match.render_skeleton(original)
            for arm, value in result.items():
                if repr(value) != repr(original) or text != ns.match.render_skeleton(value):
                    raise ValueError(f"Different {arm} winner in {sid}")
            moves += repr(original) != repr(tree)
            digest.update((repr((sid, original, text)) + "\n").encode())
            total += 1
            if not full and total == 32:
                break
        stats = summarize(native)
    result = dict(nodes=total, candidates=candidates, moved=moves, groups=groups,
                  launch_s=launch, search_s=times, sha256=digest.hexdigest(), worker=stats)
    check_search(result, full)
    return result


def check_search(result, full):
    """Agreement alone cannot detect all three implementations drifting together."""
    expected = (([2436, 6341, 1288, 2712], 4186860, 3031,
                 "026eff99bfd374ee84e8d8c203ccd32bda1728f0279f929476b41123ff721e52")
                if full else ([8] * 4, 23660, 6,
                              "c4dc0b4a35fb988d19e36ddd0da856c46e465b5f80a720e9e921e4be86736708"))
    if tuple(result[k] for k in ("groups", "candidates", "moved", "sha256")) != expected:
        raise ValueError("Historical search changed")
    groups = result["groups"]
    if (result["nodes"] != sum(groups) or
            [result["worker"][k] for k in ("single", "sent", "above")]
            != [groups[0], groups[1]+groups[2], groups[3]]):
        raise ValueError("Coverage changed")


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def measure(arm):
    before = perf_counter()
    cpu = process_time()
    with (ns.NativeSearch() if arm == "native" else nullcontext()) as worker:
        launch = perf_counter() - before
        search = {"native": worker, "python": ns.python_search, "ordinary": None}[arm]
        with (patch.object(ns.match, "shape_resort", search) if search else nullcontext()):
            start = perf_counter()
            nodes, problems = ns.match.load_nodes(ROOT / "data")
            middle = perf_counter()
            report = ns.match.build_report(nodes, problems)
            stop = perf_counter()
        used = process_time() - cpu
        peak = peak_mib()
        stats = summarize(worker) if worker else None
    duration = perf_counter() - before
    digest = fingerprint(report)
    if len(nodes) != 12777 or problems or digest != REPORT:
        raise ValueError((arm, len(nodes), len(problems), digest))
    if worker and worker.sent + worker.single + worker.above != len(nodes):
        raise ValueError("Incomplete coverage of the real load")
    return dict(arm=arm, nodes=len(nodes), problems=len(problems), report_sha256=digest,
                ordered_sha256=fingerprint([[asdict(n) for n in nodes], problems]),
                launch_s=launch, load_s=middle-start, report_s=stop-middle, seconds=duration,
                cpu_s=used, parent_peak_mib=peak, worker=stats)


def trial():
    output = {}
    for arm in ARMS:
        start = perf_counter()
        raw = subprocess.check_output(
            [sys.executable, "-B", "-m", "experiments.native_shape_trial", arm],
            cwd=ROOT, timeout=300)
        row = json.loads(raw)
        row["process_wall_s"] = perf_counter() - start
        if row["arm"] != arm:
            raise ValueError("Incorrect arm")
        output[arm] = row
    if len({row["ordered_sha256"] for row in output.values()}) != 1:
        raise ValueError("Different ordered records")
    return output


def environment():
    paths = ("scripts/match_signatures.py", "experiments/native_shapes.py",
             "experiments/native_shape_trial.py", "experiments/shape_probe.py",
             "experiments/rust_executor/src/bin/shape_search.rs")
    return dict(python=platform.python_version(), system=platform.system(),
                binary_sha256=sha256(ns.EXE.read_bytes()).hexdigest(),
                sources={path: sha256((ROOT / path).read_text(encoding="utf8").encode()).hexdigest()
                         for path in paths})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("pilot", "full", "load", *ARMS))
    study = parser.parse_args().study
    if study in ARMS:
        result = measure(study)
    else:
        before = environment()
        data = trial() if study == "load" else compare(study == "full")
        if environment() != before:
            raise ValueError("Probe inputs changed")
        result = dict(study=study, environment=before, data=data)
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    main()
