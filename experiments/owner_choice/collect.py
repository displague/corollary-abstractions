"""Check every completed run before grouping reports. No inference or network."""

import argparse
import json
from pathlib import Path

from .trial import READERS, NAMES


def collect(folder):
    def load(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    standard = {name: load(name if name != "nearest" else "retry/nearest") for name in NAMES}
    native = {name: load("native-" + name) for name in READERS}
    diagnostics = load("diagnostics")
    shared = standard["reference"]["pins"]
    for name, run in standard.items():
        if run["name"] != name:
            raise ValueError("Mislabeled input")
        if name == "reference":
            if run["meta"].get("model") != "Qwen/Qwen2.5-1.5B-Instruct":
                raise ValueError("Wrong reference")
        elif run["meta"]["backend"] != "experiments.owner_choice.learn":
            raise ValueError("Expected the Python backend")
        for pop in ("pilot", "fresh"):
            result = run["populations"][pop]
            if len(result["wins"]) != 420 or len(result["actions"]["pair_bits"]) != 45:
                raise ValueError("Incomplete score stream")
    calls = fallbacks = 0
    comparisons = {}
    for name, replay in native.items():
        baseline = standard[name]
        if (baseline["name"] != name or replay["name"] != name
                or replay["pins"] != shared or baseline["pins"] != shared):
            raise ValueError("Unexpected model or protocol")
        calls += replay["meta"]["calls"]
        fallbacks += replay["meta"]["fallbacks"]
        if replay["meta"]["backend"] != "experiments.owner_choice.native" or not replay["meta"]["calls"]:
            raise ValueError("No native calls")
        comparisons[name] = {}
        for pop in ("pilot", "fresh"):
            x, y = baseline["populations"][pop], replay["populations"][pop]
            if {k: v for k, v in x.items() if not k.endswith("_time")} != {
                    k: v for k, v in y.items() if not k.endswith("_time")}:
                raise ValueError(f"Changed conversation or output for {name} {pop}")
            proof = x["proofs"]
            oracle = diagnostics[name][pop]["original_proofs_and_pairs"]
            if oracle["original"] != [proof["correct"], proof["pairs"]] or oracle["all"] != [420, 45]:
                raise ValueError("Unreproduced sentence diagnostic")
            reference = standard["reference"]["populations"][pop]

            def overlap(left, right, target):
                return {label: sum((a == target, b == target) == flags
                                   for a, b in zip(left, right, strict=True))
                        for label, flags in (("both", (True, True)), ("neither", (False, False)),
                                             ("tiny_only", (True, False)), ("qwen_only", (False, True)))}
            comparisons[name][pop] = dict(
                turns=overlap(x["wins"], reference["wins"], "+"),
                pairs=overlap(x["actions"]["pair_bits"], reference["actions"]["pair_bits"], "1"))
    return dict(native_calls=calls, fallbacks=fallbacks, against_reference=comparisons,
                standard=standard, native=native, diagnostics=diagnostics, plain=load("plain"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    result = collect(parser.parse_args().folder)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))
