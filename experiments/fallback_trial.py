"""ADR 0059. Three people present in both reports, with the name order fixed."""

import argparse
from collections import Counter
import json
from statistics import quantiles

import torch

from fallback_history import OUTPUT as HISTORY
from gap_trial import Claim, Probe, ROOT, digest_lf, factory, offline, persist, request, supplied
from person_chat import controls, evaluate
from person_history import models
from person_reader import SEEDS
from speaker_policy import Policy

CASES = ROOT/"fallback_cases.json"
OUTPUT = ROOT/"fallback_trial.json"
METHODS = ("original", "other", "recorded", "strict", "open", "supported")


def scenario(case, i, lower):
    a, b, c = (p.casefold() for p in case["people"])
    x, y, z, w = case["limits"]
    lines = case["turns"]
    if (len({a, b, c}) != 3 or len({x, y, z, w}) != 4 or len(lines) != 12
            or any(type(n) is not int or n < 1 for n in (x, y, z, w))):
        raise ValueError("Unexpected case shape")

    def get(j, act, owner, value, source=None):
        text = lines[j].lower() if lower and j in (3, 4) else lines[j]
        return Claim(act, case["name"], case["unit"], value, owner, source, text)

    facts = [get(j, "assert", p, n) for j, (p, n) in enumerate(((a, x), (b, y), (c, z)))]
    flags = [(False, i >= 6), (True, i >= 6)]
    claims = [get(3, "uncertain" if i >= 6 else "assert", a, w, b),
              get(4, "uncertain", b, w, a)]
    questions = [get(j, "ask", p, None) for j, p in enumerate((a, b, c, None), 5)]
    return facts, claims, flags, questions, None


def audit(groups, vocab, *, authors=("bc", "bd")):
    if set(groups) != set(authors) or any(len(cases) != 12 for cases in groups.values()):
        raise ValueError("Missing families")
    result = {}
    for group, cases in groups.items():
        counts = Counter()
        for i, case in enumerate(cases):
            people = [w.casefold() for w in case["people"]]
            counts["known_term"] += case["name"] in vocab
            for lower in (False, True):
                facts, reports, _, questions, _ = scenario(case, i, lower)
                for claim in (*facts, *reports, *questions):
                    if request(claim.text):
                        supplied(claim)
                    else:
                        counts["blocked"] += 1
                orders = []
                for claim in reports:
                    t = request(claim.text)
                    if not t:
                        counts["blocked_report"] += 1
                        continue
                    order = [w for w in t.tokens if w in people]
                    if sorted(order) != sorted(people):
                        raise ValueError(f"Unexpected people in {group}{i+1}")
                    orders.append(order)
                    counts["late_speaker"] += t.tokens.index(claim.speaker) >= 2
                if len(orders) == 2 and not lower:
                    counts["fixed"] += orders[0] == orders[1]
                    counts["a_first"] += orders[0].index(people[0]) < orders[0].index(people[1])
            for text in case["turns"][9:]:
                t = request(text)
                if not t:
                    counts["blocked_control"] += 1
                elif ([v for _, v in t.quantities] != [case["limits"][3]]
                      or case["name"] not in t.tokens or case["unit"] not in t.tokens):
                    raise ValueError("Invalid control")
        result[group] = dict(counts)
    return result


def scripts(make, groups, *, keep):
    times, records, counts = [], {}, Counter()
    for name, cases in groups.items():
        for i, case in enumerate(cases):
            by_condition = {}
            for omit in (False, True):
                pair = []
                for lower in (False, True):
                    row = evaluate(make, *scenario(case, i, lower), omit=omit, times=times, keep=True)
                    observer = case["people"][2].casefold()
                    row["observer"] = row["people"].count(observer)
                    row["other_attributions"] = sum(r["attributed"] for k, r in row["rows"].items()
                                                    if k not in ("first", "reverse"))
                    if row["other_attributions"]:
                        row["complete"] = False
                    row["pending_steps"] = sum(bool(r["pending"]) for r in row["rows"].values())
                    row["invalid_changes"] = sum(r["unsafe"] or r["dispute"] or r["lex"]
                                                 for r in row["rows"].values())
                    if not keep:
                        del row["rows"]
                    counts.update({k: v for k, v in row.items() if type(v) in (bool, int)})
                    label = ("absent" if omit else "present")+("_lower" if lower else "_original")
                    by_condition[label] = row
                    pair.append(row)
                counts["absent_pairs" if omit else "present_pairs"] += all(r["complete"] for r in pair)
            counts["families"] += all(r["complete"] for r in by_condition.values())
            records[f"{name}{i+1}"] = by_condition
    return dict(counts=dict(counts), rows=records), quantiles(times, n=20, method="inclusive")[-1]


def run(groups, recorded=None):
    with models() as (hashes, prior, pointer, panels):
        if hashes != json.loads(HISTORY.read_bytes())["earlier"]["hashes"]:
            raise ValueError("Changed readers")
        info = audit(groups, pointer.vocab)
        owner = prior["owners"]
        probe = Probe(pointer.vocab, owner, pointer)
        combined = panels["combined"]
        methods = {k: Policy(k, owner, combined) for k in METHODS if k not in ("original", "strict")}
        methods.update(original=None, strict=combined)
        for seed, reader in zip(SEEDS, combined.models, strict=True):
            methods[f"strict-{seed}"] = reader
            methods[f"supported-{seed}"] = Policy("supported", owner, reader)
        scores, timing = {}, {}
        print(info, flush=True)
        for name, reader in methods.items():
            make = factory(dict(prior, speaker=reader) if reader else prior, probe)
            score, p95 = scripts(make, groups, keep=name in ("original", "strict", "supported"))
            score["controls"] = controls(make, groups)
            scores[name] = score
            timing[name] = recorded[name] if recorded else p95
            s = score["counts"]
            print(name, *(s[k] for k in ("complete", "families", "exact", "wrong", "wrong_names",
                                        "observer", "report_writes", "invalid_changes")),
                  "controls", len(score["controls"]["effects"]), "ms", round(p95, 2), flush=True)
        return dict(hashes=hashes, design=info, scores=scores, warm_p95_ms=timing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = run(json.loads(CASES.read_bytes()),
                     json.loads(OUTPUT.read_bytes())["warm_p95_ms"] if args.check else None)
        result.update(cases_sha256_lf=digest_lf(CASES), history_sha256_lf=digest_lf(HISTORY))
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
