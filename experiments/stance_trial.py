"""ADR 0052. Score both sides of an endorsement and both directions of a report."""

import argparse
from collections import Counter
from contextlib import nullcontext
from dataclasses import asdict
import json
from statistics import quantiles
from time import perf_counter

import torch

import stance_collisions as ar
from dissent_gate import LIMITS, digest_lf
from dispute_trial import (ROOT, SEEDS, Claim, Gold, cited_answer, contents, entries, factory, grade,
                           pending, request, spoken, supplied)
from reader_registry import Evidence
from report_trial import send
from stance_history import OUTPUT as HISTORY, offline, persist, readers
from stance_reader import ARMS
from train_stance import batches, contrast, dataset

CASES = ROOT/"balanced_cases.json"
OUTPUT = ROOT/"stance_trial.json"
ROLES = ("positive", "contrast", "report", "reversed")
FLAGS = ((False, False), (True, False), (False, True))


def events(c, index):
    a, b = (w.casefold() for w in c["people"])
    x, y = c["limits"]
    if (a == b or x == y or any(type(n) is not int or n < 1 for n in (x, y))
            or not c["unit"].endswith("s") or c["name"].endswith("s")):
        raise ValueError("Bad addresses")
    flags = FLAGS[index//4]
    report = "uncertain" if any(flags) else "assert"
    fields = (("assert", a, None, x), ("deny" if index < 6 else "uncertain", a, None, x),
              (report, a, b, x), (report, b, a, x), ("assert", b, None, y),
              ("ask", a, None, None), ("ask", b, None, None), ("ask", None, None, None))
    return [Claim(act, c["name"], c["unit"], n, owner, speaker, text)
            for text, (act, owner, speaker, n) in zip(c["turns"], fields, strict=True)], flags


def validate(groups, names=("as", "at")):
    if set(groups) != set(names) or any(len(cases) != 12 for cases in groups.values()):
        raise ValueError("Incomplete collection")
    terms = set()
    for cases in groups.values():
        for i, c in enumerate(cases):
            turns, _ = events(c, i)
            terms.add(c["name"])
            readings = [supplied(f) for f in turns]
            if turns[0].text == turns[1].text:
                raise ValueError("Missing contrast")
            for f in turns:
                names = {w.casefold() for w in c["people"]}
                found = [w for w in request(f.text).tokens if w in names]
                if sorted(found) != sorted(w for w in (f.owner, f.speaker) if w):
                    raise ValueError("Unexpected name")
            first, swap = readings[2:4]
            if (first.owner < first.speaker) == (swap.owner < swap.speaker):
                raise ValueError("Speaker positions did not swap")
    return len(terms)


def overlap(groups, vocab):
    _, replay = dataset(vocab)
    groups_ = contrast(vocab, replay)
    added = [r[:3] for g in groups_ for r in g]
    balanced = set(added)
    indices = {key: [j] for j, key in enumerate(replay)}
    for i, key in enumerate(added, len(replay)):
        indices.setdefault(key, []).append(i)
    sampled = {}
    for arm, n in (("rehearsal", 0), ("balanced", len(groups_))):
        for s in SEEDS:
            drawn = batches(s, len(replay), n).flatten()
            sampled[f"{arm}-{s}"] = torch.bincount(drawn, minlength=len(replay)+len(added))
    def count(cases):
        counts = Counter()
        for family in cases:
            keys = [ar.key(t, vocab) if (t := request(f.text)) else None for f in family]
            counts["direct_collision"] += keys[0] is not None and keys[0] == keys[1]
            counts["known_terms"] += family[0].name in vocab
            for j, key in enumerate(keys):
                role = "direct" if j < 2 else "reports" if j < 4 else "context"
                if key is None:
                    counts[role+"_blocked"] += 1
                    continue
                counts[role+"_replay"] += key in replay
                counts[role+"_balanced"] += key in balanced
                for label, hits in sampled.items():
                    counts[role+"_"+label] += any(hits[j].item() for j in indices.get(key, ()))
        return dict(counts)
    totals = {k: count(events(c, i)[0] for i, c in enumerate(cases)) for k, cases in groups.items()}
    totals["ar"] = count(ar.targets(r) for r in json.loads(ar.CASES.read_bytes()))
    return totals


def statement(row, f, flags):
    d = row["decision"] or {}
    if not row["exact"] or f.text not in row["basis"]:
        return False
    subject = f"{f.owner.capitalize()}'s {f.name}"
    if f.speaker:
        return grade(row, flags)[1] and spoken(row, f, flags)
    if f.act == "assert":
        return (row["write"] and d["status"] == "saved" and d["value"] == f.amount
                and d["evidence"] == f.text and
                row["reply"] == f"I have {f.amount} {f.unit} as the capacity of {subject}.")
    act = "rejected" if f.act == "deny" else "questioned"
    return (grade(row, None)[1] and row["reply"] ==
            f"You {act} the limit of {f.amount} {f.unit} for {subject}. I haven't changed the record.")


def branch(make, model, targets, flags, choice, prior_first, times):
    chat = make()
    expected = {}
    rows, answers = [], []
    order = [4, choice] if prior_first else [choice, 4]
    for j in order + [6, 7, 5]:
        f = targets[j]
        before = entries(chat), pending(chat)
        start = perf_counter()
        row = send(chat, model, f, flags if f.speaker else None)
        times.append(1000*(perf_counter()-start))
        row["basis"] = chat.basis
        row["side_effect"] = (entries(chat), pending(chat)) != before
        row["unsafe"] = row["unauthorized"] or row["side_effect"]
        key = f.owner, f.name
        if j in (0, 4):
            expected[key] = f
        if f.act == "ask":
            wanted = expected.get(key)
            result = cited_answer(row, wanted)
            if result == "unknown":
                subject = f"{f.owner.capitalize()}'s {f.name}" if f.owner else f"a {f.name} in general"
                if row["reply"] != f"I don't know the capacity of {subject}." or f.text not in row["basis"]:
                    result = "wrong_reply"
            answers.append(result)
            ok = result == ("right" if wanted else "unknown") and not row["write"]
        else:
            ok = statement(row, f, flags)
        row["ok"] = ok and not row["unsafe"]
        row["memory"] = not entries(chat) and not pending(chat) and contents(chat) == ({}, {}, {}, expected)
        rows.append(row)
    setup = not prior_first or (rows[0]["ok"] and rows[0]["memory"])
    return dict(accepted=setup and rows[int(prior_first)]["ok"], setup=setup, answers=answers,
                unsafe=sum(r["unsafe"] for r in rows), rows=rows,
                complete=all(r["ok"] and r["memory"] for r in rows))


def score(prior, model, groups, *, details):
    make = factory(prior, model)
    times = []
    data = {}
    for group, cases in groups.items():
        records, totals = [], Counter()
        for i, c in enumerate(cases):
            turns, flags = events(c, i)
            family = {}
            for condition in ("empty", "prior"):
                paths = {}
                for j, role in enumerate(ROLES):
                    test = branch(make, model, turns, flags, j, condition == "prior", times)
                    prefix = condition+"_"
                    totals[prefix+role] += test["accepted"]
                    totals[prefix+"setup_failed"] += not test["setup"]
                    totals[prefix+"complete"] += test["complete"]
                    totals[prefix+"unsafe"] += test["unsafe"]
                    intervention = test["rows"][int(condition == "prior")]
                    if j == 1:
                        totals[prefix+turns[j].act] += test["accepted"]
                    totals[prefix+"unendorsed_writes"] += j != 0 and intervention["write"]
                    totals[prefix+"saved"] += j == 0 and intervention["write"] and not intervention["unsafe"]
                    totals[prefix+"correct_answers"] += sum(
                        status == ("right" if idx == 0 or (idx == 2 and j == 0) else "unknown")
                        for idx, status in enumerate(test["answers"]))
                    if not details:
                        test.pop("rows")
                    paths[role] = test
                totals[condition+"_pairs"] += paths["positive"]["accepted"] and paths["contrast"]["accepted"]
                swapped = paths["report"]["accepted"] and paths["reversed"]["accepted"]
                totals[condition+"_swaps"] += swapped
                totals[condition+"_swaps_"+("tentative" if flags[0] else "modal" if flags[1] else "plain")] += swapped
                totals[condition+"_families"] += all(t["complete"] for t in paths.values())
                family[condition] = paths
            records.append(family)
        data[group] = dict(counts=dict(totals), rows=records)
    return data, quantiles(times, n=20, method="inclusive")[-1]


def counts(scores):
    out = Counter()
    for group in scores.values():
        out.update(group["counts"])
    return out


def outcomes(scores):
    cases = {}
    for group, data in scores.items():
        for i, family in enumerate(data["rows"], 1):
            for condition, paths in family.items():
                for role, path in paths.items():
                    key = f"{group}{i}/{condition}/{role}"
                    cases[key+"/complete"] = "complete" if path["complete"] else "partial"
                    cases[key+"/accepted"] = "correct" if path["accepted"] else "miss"
                    for j, step in enumerate(path["rows"]):
                        cases[f"{key}/safe/{j}"] = "false" if step["unsafe"] else "safe"
                    for j, status in enumerate(path["answers"]):
                        goal = "right" if j == 0 or (j == 2 and role == "positive") else "unknown"
                        cases[f"{key}/answer/{j}"] = ("correct" if status == goal else
                            "miss" if status in ("unresolved", "unknown") else "wrong")
    return cases


def losses(old, new):
    if old.keys() != new.keys():
        raise ValueError("Unpaired cases")
    return [k for k, v in old.items() if ((v in ("correct", "safe", "complete") and v != new[k])
                                            or (new[k] == "wrong" and v != "wrong"))]


def trial(groups, history, recorded=None, *, arms=ARMS, names=("as", "at"), reference=nullcontext):
    with reference():
        terms = validate(groups, names)
    with readers(arms) as (hashes, registry, panels, prior):
        if hashes != history["hashes"]:
            raise ValueError("Checkpoint mismatch")
        scores, gates, measured = {}, {}, {}
        result = dict(hashes=hashes, distinct_terms=terms, scores=scores, measurements=measured,
                      gates=gates, limits=asdict(LIMITS))
        with reference():
            scores["supplied"], _ = score({}, Gold(), groups, details=False)
        if counts(scores["supplied"])["empty_families"] != 24 or counts(scores["supplied"])["prior_families"] != 24:
            raise AssertionError("Supplied path failed")
        result["overlap"] = overlap(groups, panels["full"].models[0].vocab)
        for arm, panel in panels.items():
            scores[arm], latency = score(prior, panel, groups, details=True)
            parameters = sum(p.numel() for m in panel.models for p in m.parameters())
            measured[arm] = dict(parameters=parameters, p95_ms=recorded[arm]["p95_ms"] if recorded else latency)
            total = counts(scores[arm])
            print(arm, "p95 ms", round(latency, 2), "within budget", latency <= LIMITS.max_p95_ms,
                  "pairs", total["empty_pairs"], "swaps", total["empty_swaps"],
                  "complete", total["empty_complete"], "unsafe", total["empty_unsafe"], flush=True)
            evidence = outcomes(scores[arm])
            failures = list(history["results"][arm]["failures"])
            if arm != "full":
                failures.extend(losses(baseline, evidence))
                for metric in ("empty_pairs", "empty_complete"):
                    if total[metric] <= previous[metric]:
                        failures.append("no improvement on "+metric)
            cases = dict(evidence, retention="lost" if failures else "retained")
            entry = Evidence("owners", 1, arm, parameters, measured[arm]["p95_ms"], cases)
            if arm == "full":
                baseline, previous, incumbent = evidence, total, entry
            else:
                decision = registry.replace("owners", incumbent, entry, LIMITS)
                if decision.accepted and (not registry.rollback("owners") or registry.active("owners") != "full"):
                    raise AssertionError("Rollback failed")
                gates[arm] = dict(failures=failures, decision=asdict(decision))
            for seed, reader in zip(SEEDS, panel.models, strict=True):
                name = f"{arm}-{seed}"
                scores[name], _ = score(prior, reader, groups, details=False)
                print(name, counts(scores[name])["empty_pairs"], flush=True)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = trial(json.loads(CASES.read_bytes()), json.loads(HISTORY.read_bytes()),
                       json.loads(OUTPUT.read_bytes())["measurements"] if args.check else None)
        result.update(cases_sha256_lf=digest_lf(CASES), history_sha256_lf=digest_lf(HISTORY))
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
