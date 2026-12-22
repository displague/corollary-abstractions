"""Offline AnTT pilot for ADR 0084. Requires a trusted build of the pinned Git checkout."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
from statistics import median
import subprocess
import tempfile
import time


PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
SOURCE = Path(__file__).with_name("Lib.antt")
THEOREMS = ("logicRule", "pointwise", "equalSets", "rejectWrongPair",
            "reportKeeps", "hypothesisKeeps", "assertionWrites")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def mutations(source):
    """Change just one statement or one executable clause, keeping the proofs fixed."""
    swaps = {
        "wrong_pair": ("(union (inter a b) (inter a c) x).0", "(union (inter a b) (inter b c) x).0"),
        "report_writes": ("nextFact old (report who p) = old", "nextFact old (report who p) = p"),
    }
    for key, (old, new) in swaps.items():
        if source.count(old) != 1:
            raise ValueError(f"The source of {key} changed")
        yield key, source.replace(old, new)


def trial(root, *, show=False):
    """Measure separate invocations with fresh cache, then one warm invocation."""
    tools = root / "target/release"
    source = SOURCE.read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="corollary-distribute-") as folder:
        work = Path(folder)
        (work / "src").mkdir()
        entry = work / "src/Lib.antt"
        entry.write_text(source, encoding="utf-8")
        project = {"name": "transfer", "mounts": {"std": str(root/"lib")}}
        (work / "antt-project.json").write_text(json.dumps(project), encoding="utf-8")
        cache = work / "valid"
        cache.mkdir()
        times = {}

        def run(label, args, expected=0):
            env = dict(os.environ, ANTT_CACHE_DIR=str(cache))
            start = time.perf_counter()
            proc = subprocess.run(args, cwd=work, env=env, text=True, encoding="utf-8",
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
            times[label] = round(1000*(time.perf_counter()-start), 3)
            if proc.returncode != expected:
                raise RuntimeError(f"{label} exited {proc.returncode}\n{proc.stdout[-2000:]}")
            # Both tools echo absolute paths. Normalize just the per-trial directory.
            return proc.stdout.replace(str(work), "<work>")

        check = [tools / "antt", "check", "-j", "6", "src"]
        cold = run("fresh", check)
        names = [f"transfer.{name}" for name in THEOREMS]
        reveal = [arg for name in names for arg in ("--show", name)]
        core = run("recheck", [tools / "antt-core", "-j", "6", "--kernel", "proved", *reveal, cache])
        if show:
            print(core)
        if (any(f'"{name}" :' not in core for name in names)
                or core.count("axioms: none") != len(names)
                or "native extensions enabled: none" not in core
                or not core.startswith("kernel: proved")
                or not core.rstrip().endswith("passed")):
            raise ValueError(f"Missing slow-kernel evidence\n{core[-1000:]}")
        lines = core.splitlines()
        statements = [line for line in lines if line.startswith(tuple(f'"{n}" :' for n in names))]
        warm = run("warm", check)
        if "unchanged since it was last checked" not in warm:
            raise ValueError("The repeat did not reuse a checked declaration")
        refusals = {}
        valid = cache
        for key, corrupted in mutations(source):
            entry.write_text(corrupted, encoding="utf-8")
            cache = shutil.copytree(valid, work / (key + "_warm"))
            changed = run(key + "_warm", check, expected=1)
            cache = work / (key + "_fresh")
            cache.mkdir()
            refusal = run(key + "_fresh", check, expected=1)
            theorem = {"wrong_pair": "pointwise", "report_writes": "reportKeeps"}[key]
            if any(f"TypeMismatch: in `{theorem}`" not in log for log in (changed, refusal)):
                raise ValueError(f"Expected type mismatch\n{changed}\n{refusal}")
            refusals[key] = dict(changed=changed.strip(), fresh=refusal.strip())
        return {"time_ms": times, "core_sha256": digest(core.encode()),
                "core": lines[:4] + [line for line in lines if "axioms: none" in line] + ["passed"],
                "statements": statements,
                "fresh": cold.strip(), "warm": warm.strip(), "refusals": refusals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("antt", type=Path, help="Path to the built repository's antt directory")
    parser.add_argument("--show", action="store_true", help="Show the elaborated terms and dependencies")
    parser.add_argument("--output", type=Path, help="Save the timing and evidence JSON to a new file")
    args = parser.parse_args()
    root = args.antt.resolve()
    pin = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if pin != PIN:
        raise ValueError(f"Expected {PIN}, saw {pin}")
    subprocess.run(["git", "diff", "--quiet", "HEAD", "--", "."], cwd=root, check=True)
    hashes = {name: digest((root/"target/release"/name).read_bytes()) for name in ("antt", "antt-core")}
    source = SOURCE.read_text(encoding="utf-8")
    rows = [trial(root, show=args.show and not i) for i in range(5)]
    if len({r["core_sha256"] for r in rows}) != 1:
        raise ValueError("Elaborated terms differed between trials")
    times = [r.pop("time_ms") for r in rows]
    medians = {key: median(run[key] for run in times) for key in times[0]}
    result = dict(revision=pin, binaries=hashes, source_sha256=digest(source.encode()),
                  corrupted_sha256={k: digest(v.encode()) for k, v in mutations(source)},
                  median_ms=medians, trials_ms=times, first=rows[0])
    if args.output:
        with args.output.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(result, out, indent=2, ensure_ascii=False)
            out.write("\n")
    print(json.dumps(medians, indent=2))


if __name__ == "__main__":
    main()
