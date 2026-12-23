"""ADR 0097. Score the frozen public contrasts without loading other question sets.

Use score(rows, groups, choices) for existing source-order program lists.
Use decode(samples, logits) for already masked joint operation/address scores.
No question text, row predictions, or new model weights are written.
"""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

import torch

from operation_program import Program, Python
import question_families as families
import requested_program as reader


RESULTS = Path(__file__).resolve().parent / "results"
REPORT = RESULTS / "question_contrasts.json"
CHANGES = ("pair", "direction", "operation", "operation_and_pair")


def execute(sample, choice):
    if choice is None:
        return None
    return Program.decode(choice).execute(sample[0].values, Python)


def score(rows, groups, choices):
    """Score one ordered iterable of canonical triples or None. Arithmetic may fail.

    A malformed program or shifted list is an interface error. A valid
    program with no integer result remains in every applicable denominator.
    Rows and groups come from question_families.roster().
    """
    choices = [tuple(p) if p is not None else None for p in choices]
    values = [execute(r.sample, p) for r, p in zip(rows, choices, strict=True)]
    numeric = {i for i, r in enumerate(rows) if values[i] == r.answer}
    bound = [i for i, r in enumerate(rows) if r.target is not None]
    exact = {i for i in bound if choices[i] == rows[i].target}
    matched = [i for g in groups for i in g]
    if len(set(matched)) != len(matched) or not set(matched).issubset(bound):
        raise ValueError("Expected disjoint, labelled groups")
    if any(len({rows[i].target for i in g}) < 2 for g in groups):
        raise ValueError("Missing program contrast")

    def answers(indices):
        right = sum(i in numeric for i in indices)
        unscored = sum(values[i] is None for i in indices)
        return dict(total=len(indices), right=right, wrong=len(indices)-right-unscored,
                    unscored=unscored)

    def programs(indices):
        proposed = [i for i in indices if choices[i] is not None]
        result = answers(indices)
        result.update(operation=sum(choices[i][0] == rows[i].target[0] for i in proposed),
                      unordered=sum(set(choices[i][1:]) == set(rows[i].target[1:]) for i in proposed),
                      ordered=sum(choices[i][1:] == rows[i].target[1:] for i in proposed),
                      exact=sum(i in exact for i in indices),
                      incidental=sum(i in numeric and i not in exact for i in indices))
        for op, name in ((1, "reverse_subtract"), (3, "reverse_divide")):
            reverse = [i for i in indices if rows[i].target[0] == op
                       and rows[i].target[1] > rows[i].target[2]]
            result[name] = dict(total=len(reverse), exact=sum(i in exact for i in reverse))
        return result

    def complete(parts):
        return dict(total=len(parts), exact=sum(exact.issuperset(g) for g in parts),
                    numeric=sum(numeric.issuperset(g) for g in parts))

    pairs = {kind: [] for kind in CHANGES}
    for group in groups:
        for i, j in combinations(group, 2):
            kind = families.change(rows[i].target, rows[j].target)
            if kind != "same":
                pairs[kind].append((i, j))
    return dict(public=answers(range(len(rows))), bound=programs(bound), matched=programs(matched),
                groups=complete(groups), pairs={k: complete(v) for k, v in pairs.items()},
                decisions_sha256=families.digest(choices))


def controls(samples):
    """Absolute difference uses mention order on ties. Only this control sees values."""
    def absolute(text):
        return (1, 0, 1) if text.values[0] >= text.values[1] else (1, 1, 0)

    return dict(sum=[(0, 0, 1)]*len(samples), subtract=[(1, 0, 1)]*len(samples),
                reversed=[(1, 1, 0)]*len(samples),
                absolute=[absolute(text) for text, _ in samples])


def decode(samples, logits):
    """Return raw and nonnegative choices for [batch, 4, slots, slots] scores.

    The caller masks illegal programs with negative infinity. Keep ADR 0091's
    raw argmax and descending argsort respectively, including tie behavior.
    """
    if (logits.ndim != 4 or logits.shape[:2] != (len(samples), 4)
            or logits.size(2) != logits.size(3) or not 1 <= logits.size(2) <= reader.SLOTS
            or torch.isnan(logits).any() or torch.isposinf(logits).any()):
        raise ValueError("Invalid program scores")
    slots = logits.size(2)

    def choice(index):
        op, pair = divmod(index, slots**2)
        return op, *divmod(pair, slots)

    raw, count = [], []
    for sample, scores in zip(samples, logits.flatten(1), strict=True):
        best = scores.argmax().item()
        raw.append(choice(best) if scores[best].isfinite() else None)
        selected = None
        for index in scores.argsort(descending=True).tolist():
            if not scores[index].isfinite():
                break
            p = choice(index)
            value = execute(sample, p)
            if value is not None and value >= 0:
                selected = p
                break
        count.append(selected)
    return raw, count


@torch.inference_mode()
def decisions(model, samples):
    """Check identical raw inputs in natural batches and perturb batch positions."""
    inputs = reader.encode(samples, model.vocab, model.arm)
    raw, count = [], []
    for start in range(0, len(samples), reader.BATCH):
        chunk = slice(start, start + reader.BATCH)
        scores = model(*(t[chunk] for t in inputs))
        a, b = decode(samples[chunk], scores)
        raw.extend(a)
        count.extend(b)
    # Exact equality of all four tensors, including padding. IDs and
    # positions are small integers, exactly representable as doubles.
    joined = torch.cat([t.flatten(1).double() for t in inputs], 1)
    _, ids = torch.unique(joined, dim=0, return_inverse=True)
    by_input = defaultdict(list)
    for i, key in enumerate(ids.tolist()):
        by_input[key].append(i)
    collisions = [g for g in by_input.values() if len(g) > 1]
    reordered = list(model.predict_many(samples[::-1]))[::-1]
    effects = dict(repeated_inputs=len(collisions), repeated_rows=sum(map(len, collisions)),
                   inconsistent=sum(len({raw[i] for i in g}) > 1 for g in collisions),
                   changed_on_reversal=sum(x != y for x, y in zip(raw, reordered, strict=True)))
    return raw, count, effects


def check_totals(result):
    """Compare the public aggregate columns only, excluding other evaluations."""
    prior = json.loads((RESULTS / "requested_trial.json").read_bytes())["public"]
    reranked = json.loads((RESULTS / "requested_controls.json").read_bytes())["results"]

    def check(name, scores, expected):
        numbers = {k: expected[k] for k in ("total", "right", "wrong")}
        if scores["public"] != dict(numbers, unscored=expected["abstain"]):
            raise ValueError(f"Changed ADR 0091 public totals for {name}")

    for key in ("absolute", "sum"):
        check(key, result["fixed"][key], prior[key])
    for name, scores in result["raw"].items():
        check(name, scores, prior[name])
        count = result["count"][name]
        check(name, count, reranked[name]["svamp"])
        if name.startswith("words-"):
            check(name, count, prior[name.replace("words-", "nonnegative-")])


def predictions(result):
    raw, count, fixed = (result[k] for k in ("raw", "count", "fixed"))
    blind = [v for k, v in raw.items() if k.startswith(("context-", "shape-"))]
    words = [raw[f"words-{s}"] for s in families.SEEDS]
    context = [count[f"context-{s}"] for s in families.SEEDS]
    constant = [fixed[k] for k in ("sum", "subtract", "reversed")]
    return dict(blind_and_constant_zero=all(v["groups"]["exact"] == 0 for v in blind + constant),
                words_complete=sum(v["groups"]["exact"] > 0 for v in words) >= 2,
                count_context_direction=sum(v["pairs"]["direction"]["exact"] > 0 for v in context) >= 2,
                absolute_beats_words=all(fixed["absolute"]["pairs"]["direction"]["exact"]
                                         > v["pairs"]["direction"]["exact"] for v in words))


def compare():
    torch.set_num_threads(1)
    audit, rows, groups, models = families.roster()
    samples = [row.sample for row in rows]
    fixed = {k: score(rows, groups, p) for k, p in controls(samples).items()}
    result = dict(roster_sha256=families.digest(audit), fixed=fixed, raw={}, count={}, batch={})
    for name, model in models.items():
        raw, count, effects = decisions(model, samples)
        result["raw"][name] = score(rows, groups, raw)
        result["count"][name] = score(rows, groups, count)
        result["batch"][name] = effects
    check_totals(result)
    result["predictions"] = predictions(result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--check", action="store_true")
    output.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = compare()
    if args.check:
        if report != json.loads(REPORT.read_bytes()):
            raise ValueError("Changed ADR 0097 scores or decisions")
        print("ADR 0097 scores and decision hashes match.")
    elif args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as stream:
            json.dump(report, stream, indent=2)
            stream.write("\n")
    else:
        print(json.dumps(report, indent=2))
