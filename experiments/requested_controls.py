"""Post-hoc matched constraints and in-generator controls, separate from ADR 0091 scores."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import torch

from quantity_literals import parse
import question_worlds
import requested_program as r
import requested_score as score
from requested_trial import CASES, PAIRS, constrained, same_facts, execute, public, training


def compare():
    models, train, held = training.load()
    original = json.loads((public.WEIGHTS/"requested_trial.json").read_bytes())
    if sha256(json.dumps(CASES).encode()).hexdigest() != original["cases"]:
        raise ValueError("Changed holdout")
    rows = public.cases("SVAMP")
    samples = [r.prepare(raw) for raw, _ in rows]
    keys = [k for k, *_ in CASES]
    fresh = {k: r.prepare(raw) for k, raw, *_ in CASES}
    ready = {k: s for k, s in fresh.items() if s}
    targets = {k: choice for k, _, choice, _ in CASES}
    vocab = models["words-11"].vocab
    identical = [(a, b) for a, b in same_facts()
                 if r.encode_one(fresh[a], vocab, "context") == r.encode_one(fresh[b], vocab, "context")]
    seen = {parse(raw).words for raw, _ in train+held}
    extra = []
    for world in question_worlds.worlds(seed=93, count=120):
        new, groups = training.synthetic([world], set())
        if groups.isdisjoint(seen):
            extra.extend(new)
            seen.update(groups)
    if not extra or len(extra) % 3:
        raise ValueError("No complete worlds")
    results = {}
    for name, model in models.items():
        choices = list(constrained(model, samples))
        values = [execute(s, p) for s, p in zip(samples, choices, strict=True)]
        svamp = score.public(rows, choices, values)
        programs = {**dict.fromkeys(keys),
                    **dict(zip(ready, constrained(model, list(ready.values())), strict=True))}
        answers = {k: execute(s, programs[k]) for k, s in fresh.items()}
        measurements = score.fresh(CASES, PAIRS, programs, answers)
        if model.arm == "words":
            recorded = "nonnegative-"+str(model.seed)
            if (original["public"][recorded]["right"] != svamp["right"]
                    or original["fresh"][recorded]["pair_exact"] != measurements["pair_exact"]):
                raise ValueError("Constrained replay changed")

        def successes(plan):
            return sum(tuple(plan[a] or ()) == targets[a] and tuple(plan[b] or ()) == targets[b]
                       for a, b in identical)

        predicted = list(model.predict_many([r.prepare(raw) for raw, _ in extra]))
        hits = [choice == gold for choice, (_, gold) in zip(predicted, extra, strict=True)]
        results[name] = dict(svamp=svamp, fresh=measurements,
                             raw_equal=successes(original["decisions"][name]),
                             constrained_equal=successes(programs), generated_hits=sum(hits),
                             complete=sum(all(hits[i:i+3]) for i in range(0, len(hits), 3)))
        print(name, svamp["right"], measurements["pair_exact"], successes(programs), results[name]["complete"])
    return dict(equal=identical, generated=len(extra)//3, results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path)
    group.add_argument("--check", type=Path, nargs="?", const=public.WEIGHTS/"requested_controls.json")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode():
        report = compare()
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            json.dump(report, f, sort_keys=True, indent=2)
            f.write("\n")
    elif json.loads(args.check.read_bytes()) != json.loads(json.dumps(report)):
        raise ValueError("Changed controls")
