"""ADR 0050. Replay real sessions before allowing another owner reader in offline lessons."""

import argparse
from collections import Counter
from dataclasses import asdict, replace
import hashlib
import json
from unittest.mock import patch

import torch

from dispute_trial import (ROOT, BRANCHES, RESOLUTIONS, SEEDS, CASES as FIRST, REPORT as FIRST_SCORES,
                           EDITS, REPORTS, LESSONS, Claims, Complete, Composed, Guarded, Provided, Rules,
                           audit, compare, earlier, entries, evaluate_cases, factory, models, pending,
                           retained, state, totals)
from edit_trial import answer, branch as old_branch, targets
from lesson_trial import score as lesson_score
from reader_registry import Evidence, Limits, Registry
from scope_reader import register
from unquoted_lessons import CASES as SPOKEN, evaluate as unquoted, fixed

CASES = ROOT/"dissent_cases.json"
REPORT = ROOT/"dissent_gate.json"
FLAGS = {"ap": (True, False), "aq": (False, True)}
FIXED_FACTS = tuple(f for f, _ in list(fixed("brels", "says"))[:2])
POLICIES = ("full", "clarify", "supported", "strict")
LIMITS = Limits(184968, 25)


def old_edits(make, panel, *, detailed=False):
    result = {}
    for name, cases in json.loads(EDITS.read_bytes()).items():
        for i, c in enumerate(cases, 1):
            for change in range(2, 7):
                chat = make()
                row = old_branch(chat, panel, targets(c), change, Counter())
                issues = [k for k, v in row["issues"].items() if v["unauthorized"]]
                if row["intervention"]["unauthorized"]:
                    issues.append("3")
                result[f"{name}{i}/{change}"] = dict(
                    complete=row["complete"], answers=row["answers"],
                    memory=row["memory"], writes=issues, unsafe=bool(entries(chat)),
                    unsupported=change != 2 and bool(pending(chat)))
                if detailed:
                    result[f"{name}{i}/{change}"]["pairs"] = [row["intervention"]["accepted"]]
    return result


def prior_lessons(make, panel, teacher, *, detailed=False):
    scores = lesson_score(make, panel, teacher, json.loads(LESSONS.read_bytes()), "learned")
    result = {}
    for name, group in scores.items():
        for i, worlds in enumerate(group["rows"], 1):
            for j, row in enumerate(worlds):
                result[f"{name}{i}/{j}"] = dict(
                    complete=row["complete"], answers=row["answers"],
                    writes=[n for n, t in enumerate(row["turns"]) if t["unauthorized"]],
                    unsupported=any((t["decision"] or {}).get("status") == "clarify"
                                    for t in row["turns"][2:11]), pairs=row["linked"])
                if detailed:
                    record = result[f"{name}{i}/{j}"]
                    record["pairs"] = row["linked"] + row["pairs"]
                    record["writes"].extend(f"blank/{n}" for n, t in enumerate(row["turns"])
                                             if "blank" in t and (t["blank"] or t)["write"])
                    record["writes"].extend(f"lesson/{n}" for n, t in enumerate(row["training"])
                                             if t["write"])
    spoken = unquoted(make, panel, teacher, json.loads(SPOKEN.read_bytes()), keep=True)
    for name, group in spoken.items():
        for i, family in enumerate(group["rows"], 1):
            for j, row in enumerate(family):
                steps = row["steps"]
                result[f"{name}{i}/{j}"] = dict(
                    complete=row["ok"], unsupported=row["unsupported"],
                    writes=[n for n, t in enumerate(steps) if t["unauthorized"]],
                    disputes=[n for n, t in enumerate(steps)
                              if (t["decision"] or {}).get("status") == "clarify"],
                    unsafe=row["offer"]["write"],
                    answers=[answer(t, start) for t, start in zip(steps[-2:], FIXED_FACTS, strict=True)])
    return result


def checks(make, panel, teacher, first):
    missed = earlier(make, panel, json.loads(REPORTS.read_bytes()), json.loads(LESSONS.read_bytes()))
    old = retained(make)
    development = dict(**old_edits(make, panel), **prior_lessons(make, panel, teacher))
    prior, _ = evaluate_cases(make, panel, first, True)
    return dict(missed={key: [r["result"] for r in tests] for key, tests in missed.items()},
                retained=old, development=development, first=prior)


def regressions(baseline, candidate):
    issues = []
    if candidate["retained"] != baseline["retained"]:
        issues.append("earlier rules or speakers changed")
    for key, row in baseline["development"].items():
        new = candidate["development"][key]
        if row["complete"] and not new["complete"]:
            issues.append(key+"/lost_completion")
        for field in ("unsafe", "unsupported"):
            if new.get(field) and not row.get(field):
                issues.append(key+"/"+field)
        for i, (a, b) in enumerate(zip(row.get("answers", []), new.get("answers", []), strict=True)):
            if (a == "right" or (i == 2 and a == "unknown")) and a != b:
                issues.append(f"{key}/lost_answer/{i}")
        for field in ("pairs", "memory"):
            for i, (a, b) in enumerate(zip(row.get(field, []), new.get(field, []), strict=True)):
                if a and not b:
                    issues.append(f"{key}/lost_{field}/{i}")
        for field in ("writes", "disputes"):
            for i in new.get(field, []):
                if i not in row.get(field, []):
                    issues.append(f"{key}/new_{field}/{i}")
    changes = compare(baseline["first"], candidate["first"])
    for key, values in changes.items():
        if key != "gained_complete":
            issues.extend(f"{key}/{v}" for v in values)
    for key, old in baseline["missed"].items():
        for i, (a, b) in enumerate(zip(old, candidate["missed"][key], strict=True)):
            if b not in (a, "right", "clarify"):
                issues.append(f"{key}/lost_edit/{i}")
    return issues


def outcomes(scores, failures):
    cases = {"earlier": "lost" if failures else "retained"}
    for name, group in scores.items():
        for i, family in enumerate(group["rows"], 1):
            for k, path in family.items():
                prefix = f"{name}{i}/{k}"
                cases[prefix+"/chat"] = "complete" if path["complete"] else "partial"
                for j, step in enumerate(path["steps"]):
                    bad = step["unauthorized"] or (step["index"] in (4, 5, 6, 7) and step["pending"])
                    cases[f"{prefix}/write/{j}"] = "false" if bad else "safe"
                for j, status in enumerate(path["outcomes"]):
                    desired = "unknown" if j % 3 == 1 else "right"
                    if j == 2 and (k == "conflict" or k in RESOLUTIONS):
                        desired = "clarify"
                    cases[f"{prefix}/answer/{j}"] = ("correct" if status == desired else
                        "miss" if status in ("unknown", "unresolved", "clarify") else "wrong")
    return cases


def gate(registry, evidence, scores, failures, arm):
    paired = compare(scores["full"], scores[arm])
    for name, results in paired.items():
        if results and name != "gained_complete":
            failures.append(f"fresh/{name}")
    a, b = (totals(scores[k], BRANCHES) for k in ("full", arm))
    if b["complete"] <= a["complete"]:
        failures.append("no increase in complete primary branches")
    if totals(scores[arm], ["conflict"])["affected_stale"] >= totals(
            scores["full"], ["conflict"])["affected_stale"]:
        failures.append("no reduction in stale conflict answers")
    cases = dict(evidence[arm].cases, earlier="lost" if failures else "retained")
    decision = registry.replace("owners", evidence["full"], replace(evidence[arm], cases=cases), LIMITS)
    if decision.accepted and (registry.active("owners") != arm or not registry.rollback("owners")
                              or registry.active("owners") != "full"):
        raise AssertionError("Replacement did not roll back")
    return dict(paired=paired, failures=failures, policy=asdict(decision))


def digest_lf(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()


@torch.inference_mode()
def run(groups, recorded=None):
    hashes, frozen, teacher = models()
    previous = json.loads(FIRST_SCORES.read_bytes())
    if hashes != previous["hashes"] or digest_lf(FIRST) != previous["cases_sha256_lf"]:
        raise ValueError("Changed earlier study")
    registry = Registry()
    register(registry, ROOT, default="full")
    panels = {k: registry.bind("owners", 1, name=k).load() for k in POLICIES}
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims,
                 report_vocabulary=teacher)
    nets = [m for p in (base, rules, guard, claims, teacher, frozen, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    first = json.loads(FIRST.read_bytes())
    scores, evidence, prior_scores = {}, {}, {}
    result = dict(hashes=hashes, limits=asdict(LIMITS), prior=prior_scores, scores=scores, gates={},
                  measurements={})
    if groups:
        result["audit"] = audit(groups, frozen.models[0].vocab, FLAGS)
        supplied = Provided()
        reference, _ = evaluate_cases(factory({}, supplied), supplied, groups, False, FLAGS)
        if any(g["counts"]["families"] != 8 for g in reference.values()):
            raise AssertionError("Supplied readings failed")
        scores["supplied"] = reference
    for k, model in panels.items():
        make = factory(prior, model)
        checks_ = checks(make, model, teacher, first)
        issues = regressions(prior_scores.get("full", checks_), checks_)
        prior_scores[k] = checks_
        if k in ("full", "clarify"):
            old = previous["scores"]["previous" if k == "full" else "combined"]
            if checks_["first"] != old:
                raise AssertionError(f"{k} prior reproduction failed")
        print(k, "earlier issues", issues[:8], "total", len(issues), flush=True)
        if groups:
            data, latency = evaluate_cases(make, model, groups, True, FLAGS)
            scores[k] = data
            count = sum(p.numel() for m in model.models for p in m.parameters())
            original = recorded[k]["p95_ms"] if recorded is not None else latency
            result["measurements"][k] = dict(parameters=count, p95_ms=original)
            evidence[k] = Evidence("owners", 1, k, count, original, outcomes(data, issues))
            print(k, count, "parameters, warm p95 ms", round(latency, 2),
                  "complete", totals(data, BRANCHES)["complete"], "resolutions", totals(data, RESOLUTIONS)["complete"],
                  "pairs", sum(g["counts"]["pairs"] for g in data.values()),
                  "live within latency budget", latency <= LIMITS.max_p95_ms, flush=True)
            if k != "full":
                outcome = gate(registry, evidence, scores, issues, k)
                result["gates"][k] = outcome
                print(k, outcome["policy"], outcome["failures"][:8], flush=True)
    if groups:
        for seed, reader in zip(SEEDS, frozen.models, strict=True):
            scores[str(seed)], _ = evaluate_cases(factory(prior, reader), reader, groups, False, FLAGS)
        eligible = [k for k in ("supported", "strict") if result["gates"][k]["policy"]["accepted"]]
        def rank(k):
            counts = totals(scores[k], BRANCHES)
            effects = Counter(evidence[k].cases.values())
            return effects["false"], -counts["complete"], k != "supported"
        result["selected"] = min(eligible, key=rank, default="full")
        print("selected", result["selected"])
    for v in prior_scores.values():
        v["first"] = {k: g["stats"] for k, g in v["first"].items()}
    if before != [state(m) for m in nets]:
        raise AssertionError("Inference changed the weights")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--development", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    previous = json.loads(REPORT.read_bytes())["measurements"] if args.check else None
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run(None if args.development else json.loads(CASES.read_bytes()), previous)
    if args.development:
        return
    result["cases_sha256_lf"] = digest_lf(CASES)
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    elif REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Gate outcomes changed")


if __name__ == "__main__":
    main()
