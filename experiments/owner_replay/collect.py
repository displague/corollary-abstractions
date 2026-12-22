"""Collect a complete offline panel. Only --measure launches inference."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import time

from experiments.owner_choice.records import digest, encode
from .benchmark import ARMS, HERE, SEEDS


NATIVE = tuple(name for name in ARMS if name.startswith(("words-", "joint-", "ridge-")))
PANEL = {"base": ("reference", "rare-sparse", *NATIVE, "rare-minilm",
                  *(f"dense-{seed}" for seed in SEEDS)),
         "native": tuple("native-" + name for name in NATIVE)}
POPS = ("household", "technical")
TIMES = ("original_time", "changed_time", "probes_time")


def measure(folder, group):
    """One fresh process per arm. The sampler is optional for inspecting saved results."""
    import psutil

    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / (group + ".jsonl")).open("x", encoding="utf8") as log:
        for name in PANEL[group]:
            args = [sys.executable, "-B", "-X", "utf8", "-m", "experiments.owner_replay.benchmark",
                    name.removeprefix("native-")]
            if group == "native":
                args.append("--native")
            start = datetime.now(timezone.utc).isoformat()
            t0 = time.monotonic()
            peak = cpu = 0
            with (folder / (name + ".json")).open("xb") as out, psutil.Popen(args, stdout=out) as proc:
                while proc.poll() is None:
                    try:
                        family = [proc, *proc.children(recursive=True)]
                        peak = max(peak, sum(p.memory_info().rss for p in family))
                        cpu = max(cpu, sum(sum(p.cpu_times()[:2]) for p in family))
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                    time.sleep(.1)
            print(json.dumps(dict(name=name, start=start, sha=sha, exit=proc.returncode,
                                  elapsed_s=round(time.monotonic()-t0, 3), sampled_peak_bytes=peak,
                                  sampled_cpu_s=round(cpu, 3))), file=log, flush=True)
            if proc.returncode:
                raise RuntimeError("Failed benchmark " + name)


def validate_population(s, name):
    for key, timing, size in (("total", "original_time", 420), ("changed", "changed_time", 420),
                              ("probes", "probes_time", 90)):
        t = s[key]
        if (t["total"] != size or t["correct"] + t["wrong"] != t["nonempty"]
                or t["nonempty"] + t["abstained"] + t["blocked"] != size
                or t["blocked"] + s[timing]["requests"] != size):
            raise ValueError("Incomplete denominator for " + name)
    for symbol, status in zip("+x-!", ("correct", "wrong", "abstained", "blocked")):
        if len(s["wins"]) != 420 or s["wins"].count(symbol) != s["total"][status]:
            raise ValueError("Inconsistent action stream for " + name)
    for h in (s["trace"], s["outcomes_digest"], s["permutation"]["digest"]):
        if not re.fullmatch("[a-f0-9]{64}", h):
            raise ValueError("Missing digest for " + name)
    for kind in ("actions",) if name == "reference" else ("actions", "proofs"):
        p = s[kind]
        bits = p["pair_bits"]
        if (len(bits) != 45 or set(bits) - {"0", "1"} or bits.count("1") != p["pairs"]
                or set(p["blocks"]) != {"0", "1", "2"}
                or any(sum(b[k] for b in p["blocks"].values()) != p[k] for k in ("pairs", "correct"))):
            raise ValueError("Incomplete pair stream for " + name)
    if s["actions"]["correct"] != s["total"]["correct"] or s["blind_pair_bound"] != 20:
        raise ValueError("Inconsistent comparison for " + name)
    if name == "reference":
        if "proofs" in s or "replay_passed" in s:
            raise ValueError("Reference cannot receive proof credit")
    else:
        proof = s["proofs"]
        passed = (proof["passes_cells"] and proof["pairs"] > s["blind_pair_bound"]
                  and proof["probes"] == 90 and s["same_nonempty"] == 420)
        if (proof["accepted"] is not passed or sum(proof["errors"].values()) + proof["correct"] != 420
                or s["replay_passed"] is not (passed and s["permutation"]["changes"] == 0)):
            raise ValueError("Inconsistent proof result for " + name)
    if name.startswith(("joint-", "ridge-")) and sum(s["attribute_counts"].values()) != 50:
        raise ValueError("Incomplete attribute check for " + name)


def overlap(candidate, control, target):
    pairs = [(a == target, b == target) for a, b in zip(candidate, control, strict=True)]
    return dict(both=pairs.count((True, True)), gained=pairs.count((True, False)),
                lost=pairs.count((False, True)), neither=pairs.count((False, False)))


def compare(candidate, control):
    result = {}
    for pop in POPS:
        a, b = (m["populations"][pop] for m in (candidate, control))
        scores = dict(turns=overlap(a["wins"], b["wins"], "+"),
                      pairs=overlap(a["actions"]["pair_bits"], b["actions"]["pair_bits"], "1"))
        if "proofs" in b:
            scores["proof_pairs"] = overlap(a["proofs"]["pair_bits"], b["proofs"]["pair_bits"], "1")
        result[pop] = scores
    return result


def semantic(summary):
    """No suffix matching. Every new field is compared unless specifically accounted for."""
    result = summary.copy()
    del result["permutation_seconds"]
    for key in TIMES:
        result[key] = {k: v for k, v in summary[key].items()
                       if k not in ("first_ms", "median_ms", "p95_ms", "seconds", "seconds_per_pair")}
    return encode(result)


def report(standard, native, runs):
    expected = set(PANEL["base"] + PANEL["native"])
    if (set(standard) != set(ARMS) or set(native) != set(NATIVE)
            or len(runs) != len(expected) or {r["name"] for r in runs} != expected
            or len({r["sha"] for r in runs}) != 1):
        raise ValueError("Missing, duplicate or mixed runs")
    for run in runs:
        if (run["exit"] != 0 or not re.fullmatch("[a-f0-9]{40}", run["sha"])
                or min(run["elapsed_s"], run["sampled_peak_bytes"], run["sampled_cpu_s"]) <= 0):
            raise ValueError("Incomplete process log")
    pins = json.loads((HERE / "pins.json").read_bytes())
    trial = json.loads((HERE.parent / "owner_choice/pins.json").read_bytes())
    ref = standard["reference"]["meta"]
    if (digest(trial) != pins["trial"] or ref["model"] != "Qwen/Qwen2.5-1.5B-Instruct"
            or ref["files"] != trial["reference"] or ref["instruction_sha256"] != trial["instruction"]
            or sha256(ref["instruction"].encode()).hexdigest() != trial["instruction"]):
        raise ValueError("Unexpected reference or protocol")
    classifiers = {method: standard["rare-" + method]["meta"]["attribute"]
                   for method in ("sparse", "minilm")}
    if (classifiers["sparse"]["training_sha256"] != classifiers["minilm"]["training_sha256"]
            or any(m["training_pairs"] != 3600 for m in classifiers.values())):
        raise ValueError("Mismatched attribute training data")
    for panel in (standard, native):
        for name, run in panel.items():
            if run["name"] != name or run["pins"] != digest(pins) or set(run["populations"]) != set(POPS):
                raise ValueError("Mislabeled or unpinned run " + name)
            for summary in run["populations"].values():
                validate_population(summary, name)
            if name == "reference":
                continue
            mode, _, arg = name.partition("-")
            backend = "native" if panel is native else "learn"
            expected_backend = "rarity" if mode == "rare" else "experiments.owner_choice." + backend
            method = {"rare": arg, "ridge": "sparse", "dense": "minilm"}.get(mode)
            m = run["meta"]
            if (m["backend"] != expected_backend or m["threads"] != 1
                    or m.get("attribute", {}).get("method") != method
                    or m.get("attribute") != classifiers.get(method)):
                raise ValueError("Unexpected backend or classifier " + name)
    calls = 0
    receipt = None
    frozen = trial["sources"] | pins["sources"]
    for name, replay in native.items():
        base = standard[name]
        meta = replay["meta"]
        stamp = encode([meta["binary"], meta["sources"]])
        if (meta["calls"] <= 0 or meta["fallbacks"] != 0 or receipt not in (None, stamp)
                or not re.fullmatch("[a-f0-9]{64}", meta["binary"])
                or any(meta["sources"].get(k) != frozen[k] for k in
                       ("owner_choice/learn.py", "owner_choice/native.py", "owner_choice/native_cost.py",
                        "rust_executor/src/choice.rs", "rust_executor/src/quantity.rs"))
                or any(meta.get(k) != v for k, v in base["meta"].items() if k not in ("backend", "load_s"))):
            raise ValueError("Native call or receipt mismatch " + name)
        receipt = stamp
        calls += meta["calls"]
        for pop in POPS:
            if semantic(base["populations"][pop]) != semantic(replay["populations"][pop]):
                raise ValueError(f"Different native result for {name} {pop}")

    against_reference = {k: compare(v, standard["reference"]) for k, v in standard.items()
                         if k != "reference"}

    def paired(control, modes):
        return {k: compare(v, standard[control + k.split("-")[1]])
                for k, v in standard.items() if k.startswith(modes)}

    return dict(standard=standard, native=native, runs=runs, native_calls=calls,
                against_reference=against_reference,
                against_words=paired("words-", ("joint-", "ridge-", "dense-")),
                against_joint=paired("joint-", ("ridge-", "dense-")))


def collect(folder):
    runs = []
    for group, names in PANEL.items():
        lines = (folder / (group + ".jsonl")).read_text(encoding="utf8").splitlines()
        batch = [json.loads(line) for line in lines]
        if {r["name"] for r in batch} != set(names):
            raise ValueError("Unexpected run roster for " + group)
        runs.extend(batch)

    def load(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    return report({n: load(n) for n in ARMS}, {n: load("native-" + n) for n in NATIVE}, runs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--measure", choices=PANEL)
    args = parser.parse_args()
    if args.measure:
        measure(args.folder, args.measure)
    else:
        print(encode(collect(args.folder)).decode())
