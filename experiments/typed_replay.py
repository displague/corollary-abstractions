"""Compare whole Chat through the same fallback on every opened population."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import boundary_replay as baseline
from boundary_replay import capture, ROLE, loss, old, score, timing
from owner_choice import plain
import typed_request as typed


ROOT = Path(__file__).resolve().parent


def build(arm):
    begin = perf_counter_ns()
    policies, _, _ = capture.load()
    fits = typed.models()
    split = perf_counter_ns()
    strategy = typed.build(arm, fits, policies["selected"])
    end = perf_counter_ns()
    return strategy, dict(prerequisites_ms=(split-begin)/1e6, build_ms=(end-split)/1e6)


def public(strategy):
    # Reuse the whole ordinary, alternating comparison with a different factory.
    with patch.object(baseline.boundary, "factory", typed.factory):
        result, wrong, correct = baseline.public(strategy)
    prior = json.loads((ROOT/"results/count_source_selected.json").read_bytes())
    if result["report"]["overall"]["default"]["outputs_sha256"] != prior["public"]["overall"]["default"]["outputs_sha256"]:
        raise ValueError("Default public answers changed")
    result.update(new_errors=sorted(wrong), correct=sorted(correct))
    return result


def histories(strategy, pairs, truth, expected):
    chat = typed.factory(strategy)
    result = {}
    for mode, schedule in capture.schedules(pairs).items():
        sessions = [capture.session(chat, lines) for lines in schedule]
        values = [loss.public_chat.extract(s["replies"][-1]) for s in sessions]
        n = len(expected)
        kinds, first, evidence = Counter(), [], []
        for i, (lines, s) in enumerate(zip(schedule, sessions, strict=True)):
            if len(lines) == 2 and loss.public_chat.extract(s["replies"][0]) is not None:
                first.append(i+1)
            trace = s["traces"][-1]
            kind = trace["kind"] if trace else ("other" if values[i] is not None else "unscored")
            kinds[kind] += 1
            if trace and values[i] != trace["total"]:
                raise ValueError("Trace lost the actual number")
            if i < n:
                hit = (kind == "count" and mode != "removed" and values[i] == truth[i]
                       and baseline.confirmed(trace, lines, expected[i], strategy.old.index))
                evidence.append("+" if hit else ".")
        result[mode] = dict(kinds=dict(kinds), first=first, strict=score.marks(values, truth, n),
                            supported=evidence.count("+"), evidence="".join(evidence),
                            supported_pairs=sum(evidence[i:i+2] == ["+", "+"] for i in range(0, n, 2)),
                            timing=timing(sessions), digest=ROLE._digest([dict(r, ns=None) for r in sessions]))
    return result


def usage(strategy):
    return {k: dict(calls=getattr(m, "calls", None), retries=getattr(m, "fallbacks", None))
            for k, m in (("speech", strategy.decisions), ("nouns", strategy.boundaries))}


def replay(arm):
    strategy, setup = build(arm)
    result = public(strategy)
    result.update(arm=arm, setup=setup, weights=typed.PIN, usage_public=usage(strategy))
    first = old.labels(old.fresh.rows(), old.pinned("inventory_context_keys.json", old.KEY))
    second = score.key(old.pinned("count_source_blind.json", score.INPUT),
                       old.pinned("count_source_keys.json", score.KEY))
    result["earlier"] = histories(strategy, old.fresh.schedule(), *first)
    result["recent"] = histories(strategy, capture.pairs(ROOT/"count_source_blind.json"), *second)
    chat = typed.factory(strategy)
    controls = [capture.session(chat, [text]) for _, text, _ in loss.CASES]
    result["older"] = [dict(digest=ROLE._digest(dict(r, ns=None)),
                            value=str(loss.public_chat.extract(r["replies"][0]))) for r in controls]
    return result


def compare(runs):
    if set(runs) != set(typed.ARMS):
        raise ValueError("Missing method")
    for arm, row in runs.items():
        if row["arm"] != arm or row["weights"] != typed.PIN:
            raise ValueError("Wrong weights")
        report = row["report"]
        if (report["overall"]["candidate"]["total"] != 1750 or report["scripts"]["total"] != 16
                or len(row["correct"]) != report["overall"]["candidate"]["correct"]
                or len(row["new_errors"]) != report["overall"]["unscored_to_wrong_number"]):
            raise ValueError("Incomplete public evaluation")
    for arm in ("words", "scope"):
        parity(runs[arm], runs["torch" if arm == "words" else "scope_torch"])


def parity(a, b):
    if (a["traces"] != b["traces"] or a["report"]["scripts"] != b["report"]["scripts"]
            or a["report"]["overall"]["candidate"]["outputs_sha256"]
            != b["report"]["overall"]["candidate"]["outputs_sha256"]
            or a["older"] != b["older"]):
        raise ValueError("Different Rust answers or public evidence")
    for group in ("earlier", "recent"):
        for mode in ("joined", "removed", "split"):
            if a[group][mode]["digest"] != b[group][mode]["digest"]:
                raise ValueError("Changed conversation")


def transition(before, after):
    known, errors = set(before["correct"]), set(before["new_errors"])
    now, wrong = set(after["correct"]), set(after["new_errors"])
    return dict(gains=len(now-known), lost=len(known-now), lost_to_wrong=len(known & wrong),
                repaired=len(errors & now), now_unscored=len(errors-now-wrong),
                kept_wrong=len(errors & wrong), created=len(wrong-errors))


def aggregate(folder):
    runs = {a: json.loads((folder/(a+".json")).read_bytes()) for a in typed.ARMS}
    compare(runs)
    # Re-establish the previous public predictions before comparing individual changes.
    references = {}
    policies, _, _ = capture.load()
    for arm, strategy, file in (("adjacent", policies["selected"], "count_source_selected"),
                                ("suffix", baseline.boundary.Strategy(policies["selected"], "suffix"), "boundary_counts")):
        result, wrong, correct = baseline.public(strategy)
        previous = json.loads((ROOT/"results"/(file+".json")).read_bytes())
        prior = previous["public"] if arm == "adjacent" else previous["study"]["suffix"]["report"]
        if (result["report"]["overall"]["candidate"]["outputs_sha256"]
                != prior["overall"]["candidate"]["outputs_sha256"] or result["report"]["scripts"] != prior["scripts"]):
            raise ValueError("Changed previous predictions")
        references[arm] = dict(correct=correct, new_errors=wrong)
    changes = {a: transition(row, runs["words"]) for a, row in {**references, **runs}.items()}
    for data in runs.values():
        data.pop("correct")
        data.pop("new_errors")
    return dict(runs=runs, to_words=changes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=(*typed.ARMS, "aggregate"))
    parser.add_argument("directory", type=Path, nargs="?")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        result = aggregate(args.directory) if args.arm == "aggregate" else replay(args.arm)
        print(json.dumps(result, sort_keys=True, indent=2))
