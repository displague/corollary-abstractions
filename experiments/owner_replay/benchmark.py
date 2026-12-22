"""One isolated, single-thread offline run of a preregistered owner comparison."""

import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

from experiments.owner_choice import audit, report, trial
from experiments.owner_choice.episodes import cases
from experiments.owner_choice.records import digest


HERE = Path(__file__).parent
SEEDS = (11, 23, 47)
ARMS = ("reference", "rare-sparse", "rare-minilm",
        *(f"{method}-{n}" for n in SEEDS for method in ("words", "joint", "ridge", "dense")))


def check(arm):
    pins = json.loads((HERE / "pins.json").read_bytes())
    expected = trial.check("reference" if arm == "reference" else "words-11")
    if pins["trial"] != expected:
        raise ValueError("Changed frozen study")
    for path, pin in pins["sources"].items():
        text = (HERE.parent / path).read_text(encoding="utf-8")
        if sha256(text.encode()).hexdigest() != pin:
            raise ValueError("Changed " + path)
    typed = json.loads((trial.RESULTS / "replay_typed.json").read_bytes())
    if {pop: audit.check(pop) for pop in audit.ADDITIONAL} != typed:
        raise ValueError("Changed independent score or controls")
    return digest(pins), typed


def load(arm, use_rust):
    mode, _, arg = arm.partition("-")
    if use_rust and mode not in ("words", "joint", "ridge"):
        raise ValueError("Unsupported backend")
    if mode in ("reference", "words"):
        return trial.load(arm, use_rust)

    import torch
    from . import attribute, joint
    from experiments.owner_choice import learn
    torch.set_num_threads(1)
    start = perf_counter_ns()
    method = {"rare": arg, "ridge": "sparse", "dense": "minilm"}.get(mode)
    model = classify = None
    meta = dict(backend="rarity", python=sys.version.split()[0], torch=str(torch.__version__),
                threads=torch.get_num_threads())
    backend = learn
    if use_rust:
        from experiments.owner_choice import native as backend
        approval = json.loads(backend.receipt())
        meta.update(binary=approval["binary"], sources=approval["sources"])
    if mode != "rare":
        model = backend.load("words", int(arg))
        meta.update(backend=backend.__name__)
    if method:
        classify, meta["attribute"] = attribute.load(method)
    infer = joint.reader(model, classify)
    meta["load_s"] = round((perf_counter_ns()-start)/1e9, 6)
    return infer, meta, model


def permutation(infer, schedule, rows):
    initial = {r["idx"][0]: r for r in rows if r["role"] == "initial" and not r["idx"][1]}
    result = []
    for c in schedule:
        if not c.revision and c.variant == "regular":
            lines = (*reversed(c.lines[:-1]), c.lines[-1])
            r = initial[c.episode]
            pred = infer(lines, c.question, None).action
            result.append((r["value"], pred, r["target"]))
    if len(result) != 180:
        raise ValueError("Missing regular question")
    return dict(changes=sum(a != b for a, b, _ in result),
                both_correct=sum(a == b == y for a, b, y in result),
                gained=sum(a != y and b == y for a, b, y in result),
                lost=sum(a == y and b != y for a, b, y in result), digest=digest(result))


def attributes(arm, schedule, rust):
    """Untimed classifier check after a population, with duplicates removed."""
    from . import attribute, joint
    from experiments.owner_choice import learn
    seen = {}
    for c in schedule:
        if c.variant == "regular" and c.revision == 0:
            for text, fact in zip(c.lines[:-1], c.facts, strict=True):
                label = fact.capacity is not None
                if seen.setdefault(text, label) != label:
                    raise ValueError("Conflicting labels")
    mode, _, arg = arm.partition("-")
    if mode == "joint":
        backend = learn
        if rust:
            from experiments.owner_choice import native as backend
        model = backend.load("words", int(arg))
        predictions = [joint.neural(model, learn.tokenize(t))[1] for t in seen]
    else:
        classify, _ = attribute.load("sparse")
        predictions = classify(list(seen))
    return Counter(("capacity" if truth else "other") + ("_hit" if truth == guess else "_miss")
                   for truth, guess in zip(seen.values(), predictions, strict=True))


def run(arm, rust=False):
    pins, typed = check(arm)
    started = perf_counter_ns()
    infer, meta, model = load(arm, rust)
    result = dict(name=arm, pins=pins, setup_ms=round((perf_counter_ns()-started)/1e6, 3),
                  meta=meta, populations={})
    for population in audit.ADDITIONAL:
        schedule = cases(population)
        bound = typed[population]["controls"]["original"]["all"]["blind_decision_pairs_upper_bound"]
        rows, trace = trial.score(schedule, audit.expected(population), infer, arm == "reference")
        summary = report.summarize(rows, trace, bound, arm == "reference")
        start = perf_counter_ns()
        summary["permutation"] = permutation(infer, schedule, rows)
        summary["permutation_seconds"] = round((perf_counter_ns()-start)/1e9, 4)
        if "proofs" in summary:
            summary["replay_passed"] = (summary["proofs"]["accepted"]
                                        and summary["permutation"]["changes"] == 0)
        if arm.startswith(("joint-", "ridge-")):
            summary["attribute_counts"] = attributes(arm, schedule, rust)
        result["populations"][population] = summary
    if rust:
        meta.update(calls=model.calls, fallbacks=model.fallbacks)
    if arm == "reference":
        import torch
        meta["peak_tensor_bytes"] = torch.cuda.max_memory_allocated()
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    with (patch("socket.socket.connect", side_effect=AssertionError("offline")) as connect,
          patch("socket.socket.connect_ex", side_effect=AssertionError("offline")) as connect_ex):
        result = run(args.arm, args.native)
        connect.assert_not_called()
        connect_ex.assert_not_called()
        print(json.dumps(result, sort_keys=True, indent=2))
