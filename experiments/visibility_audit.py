"""Exhaust the decisions visible to the natural readers. See docs/VISIBILITY-AUDIT.md.

Use one process per revision. No training and no conversational fallback.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {
    "ab": "ebbe2d82fa391d17a872c2ea458055dfe619ca3f",
    "c": "4bad50e88d1ccfbecf7f81248863b81b41f5957a",
    "current": "01083c534ae3ee11290085a06bf0fbaf38b272e6",
}
SEEDS = (11, 23, 47)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def visible_space(question, model):
    """Every operator can point to any Q position or null, independently.

    The decoder may reject that joint assignment later. Never pre-filter on
    external names, values, distinctness, the reference answer or the law.
    """
    tokens = question.tokens
    operators = tuple(i for i, token in enumerate(tokens) if token in model.OPS)
    nouns = tuple(i for i, token in enumerate(tokens) if token == "Q")
    require(operators and nouns and set(operators) == question.factors.keys()
            and set(nouns) == question.names.keys(), "cue and side-table positions disagree")
    return operators, nouns


def resolve(reader, session, question, links, row):
    """Exercise both rejection stages. Numerical equality alone never earns credit."""
    stage = "binding"
    try:
        reading = question.reading(links)
        stage = "calculation"
        steps = reader.calculate(reading, session.library)
    except reader.Clarify as error:
        return {"outcome": "miss" if row["changes"] else "decline",
                "stop": stage, "reason": str(error)}
    exact = reading.output == row["output"] and reading.changes == row["changes"]
    return {"outcome": "correct" if exact else "wrong", "output": reading.output,
            "changes": {k: str(v) for k, v in reading.changes.items()},
            "result": str(steps[-1].factor)}


def assignments(reader, session, question, row):
    operators, nouns = visible_space(question, reader.tiny)
    good = []
    for choices in product((None, *nouns), repeat=len(operators)):
        links = {i: j for i, j in zip(operators, choices) if j is not None}
        if resolve(reader, session, question, links, row)["outcome"] in ("correct", "decline"):
            good.append(choices)
    return good


def optimum(rows):
    """One vote per compatible row per decision. No vote from impossible rows."""
    covered = defaultdict(list)
    for row in rows:
        for choice in dict.fromkeys(tuple(s) for s in row["solutions"]):
            covered[choice].append(row["id"])
    if not covered:
        return {"hits": 0, "witness": None, "covered": []}
    best = max(covered, key=lambda choice: len(covered[choice]))
    return {"hits": len(covered[best]), "witness": best, "covered": covered[best]}


def summarize(rows):
    """Optimize definite, unclear and joint objectives separately. Never add maxima."""
    require(len({r["id"] for r in rows}) == len(rows), "duplicate row")
    stats = {}
    groups = defaultdict(list)
    for row in rows:
        if "tokens" in row:
            groups[tuple(row["tokens"])].append(row)
    details = []
    for label in ("definite", "unclear", "joint"):
        def included(row):
            return label == "joint" or bool(row["changes"]) == (label == "definite")

        selected = [r for r in rows if included(r)]
        stopped = [r for r in selected if "tokens" not in r]
        impossible = [r for r in selected if "tokens" in r and not r["solutions"]]
        reachable = len(selected) - len(stopped) - len(impossible)
        fixed = sum(not r["changes"] for r in stopped)
        hits = conflicts = affected = group_count = repeated = 0
        for members in groups.values():
            batch = [r for r in members if included(r)]
            if not batch:
                continue
            group_count += 1
            repeated += len(batch) > 1
            result = optimum(batch)
            hits += result["hits"]
            possible = [r["id"] for r in batch if r["solutions"]]
            gap = len(possible) - result["hits"]
            if gap:
                conflicts += 1
                affected += len(possible)
            if label == "joint" and len(batch) > 1:
                details.append({"ids": [r["id"] for r in batch], "attainable": possible,
                                "loss": gap, **result})
        stats[label] = {
            "total": len(selected), "stopped_before_binding": len(stopped),
            "extracted": len(selected) - len(stopped), "fixed_declines": fixed,
            "forced_declines_after_extraction": sum(
                not r["changes"] and "tokens" in r and len(r["solutions"]) == r["assignments"]
                for r in selected),
            "impossible": len(impossible), "individually_attainable": reachable,
            "multiple_solutions": sum(len(r.get("solutions", ())) > 1 for r in selected),
            "groups": group_count, "repeated_groups": repeated,
            "conflicting_groups": conflicts, "attainable_rows_in_conflict": affected,
            "conflict_loss": reachable - hits, "best_extracted": hits, "best_overall": hits + fixed,
        }
    return stats, details


def diagnose(reader, rows, session, policies):
    """Each policy receives the tuple alone. The scorer gets the side tables."""
    evidence = []
    decisions = {}
    for item in rows:
        changes = {k: Fraction(v) for k, v in item["changes"].items()}
        gold = dict(item, changes=changes)
        entry = dict(item)
        evidence.append(entry)
        if changes:
            intended = reader.Reading(item["output"], changes)
            entry["oracle_factor"] = str(reader.calculate(intended, session.library)[-1].factor)
        try:
            q = reader.scan(item["question"], session.lexicon, session.library)
        except reader.Clarify as error:
            entry["extraction_stop"] = str(error)
            continue
        ops, nouns = visible_space(q, reader.tiny)
        entry.update(tokens=q.tokens, output_seen_by_calculator=q.output, names=q.names,
                     factors={i: str(v) for i, v in q.factors.items()},
                     assignments=(len(nouns) + 1) ** len(ops),
                     solutions=assignments(reader, session, q, gold), policies={})
        for name, policy in policies.items():
            links = policy(q.tokens) or {}
            require(links.keys() <= set(ops) and set(links.values()) <= set(nouns),
                    f"invalid decision by {name} on {item['id']}")
            picks = tuple(links.get(i) for i in ops)
            require(decisions.setdefault((q.tokens, name), picks) == picks,
                    f"{name} changed its decision on identical cues")
            verdict = resolve(reader, session, q, links, gold)
            entry["policies"][name] = {"pointers": picks, **verdict}
    stats, repeated = summarize(evidence)
    return {"counts": stats, "repeated": repeated, "rows": evidence}


def check_policies(reader, rows, session, policies, audit, frozen):
    """Verify decisions against the unmodified benchmark and original records."""
    seen = reader.tiny.data()  # Generated cue strings for the recorded overlap flag only.
    summaries = {}
    for name, policy in policies.items():
        actual = reader.evaluate(policy, rows, seen, session)
        if frozen is not None:
            require(actual == frozen["policies"][name]["rows"], f"{name} differs from frozen rows")
        stages = Counter()
        for entry in audit["rows"]:
            row = actual[entry["id"]]
            if "extraction_stop" in entry:
                require(row["mask"] == "unread" and row["reason"] == entry["extraction_stop"],
                        "extraction mismatch")
                stages["extraction"] += 1
            else:
                record = entry["policies"][name]
                require({k: v for k, v in record.items() if k not in ("pointers", "stop")}
                        == {k: v for k, v in row.items() if k != "mask"}, "execution mismatch")
                stages[record.get("stop", "executed")] += 1
        totals = Counter(r["outcome"] for r in actual.values())
        require(totals["correct"] + totals["decline"] <= audit["counts"]["joint"]["best_overall"],
                "policy exceeded the bound")
        summaries[name] = {"stages": dict(stages), "outcomes": dict(totals)}
    return summaries


def load_weights(assets, stem, model_type, receipt):
    """Fail closed on missing or mismatched release assets, never call a training loader."""
    import torch

    notes = (ROOT / "docs/RELEASE-v0.26.0.md").read_text(encoding="utf-8")
    pins = dict(re.findall(r"^\| `(\w+\.pt)`.*?\| `([0-9a-f]{64})` \|$", notes, re.M))
    for seed in SEEDS:
        file = assets / (stem + ("" if seed == 11 else f"_s{seed}") + ".pt")
        digest = sha256(file.read_bytes()).hexdigest()
        require(pins.get(file.name) == digest, f"unverified asset {file.name}")
        model = model_type()
        model.load_state_dict(torch.load(file, map_location="cpu", weights_only=True))
        receipt[file.name] = {"sha256": digest, "seed": seed,
                              "origin": "original" if seed == 11 else "rebuilt"}
        yield str(seed), model.eval()


def replay_scale(assets, receipt):
    """The earlier role-and-pointer architecture is a separate replay only."""
    import scale_challenge
    import train_scale

    saved = json.loads((ROOT / "experiments/results/scale_dialogue.json").read_bytes())
    seen = {x for x, *_ in train_scale.training_data()}
    splits = {s: train_scale.dataset(s, 5000, i) for i, s in enumerate(("mixed", "three"))}
    for seed, model in load_weights(assets, "scale_reader_v2", train_scale.Reader, receipt):
        actual = {k: train_scale.exact(model, rows) for k, rows in splits.items()}
        actual["questions"] = scale_challenge.score(model, seen)
        require(json.loads(json.dumps(actual)) == saved[seed], f"scale replay failed for {seed}")


def run(version, source, assets):
    # Allow later commits to the audit and docs, never silently relabel changed readers.
    code = ["compare_natural", "natural_model", "natural_language", "natural_rules",
            "scale_reader", "scale_laws", "scale_chat"]
    if version == "current":
        code.extend(("train_scale", "scale_challenge"))
    paths = [f"experiments/{name}.py" for name in code]
    subprocess.run(["git", "-C", str(source), "diff", "--quiet", VERSIONS[version], "--",
                    "data", "scripts/match_signatures.py", *paths], check=True)
    sys.path.insert(0, str(source / "experiments"))
    import torch
    import compare_natural as reader

    torch.set_num_threads(2)
    require(reader.HERE == source / "experiments", "wrong reader imported")
    require(len(set(reader.tiny.ID.values())) == len(reader.tiny.ID), "cue encoding aliases")
    snapshots = {"ab": "natural_first", "c": "natural_transfer"}
    parts = ("ab", "c") if version == "current" else (version,)
    frozen = {}
    hashes = {}
    for part in parts:
        path = ROOT / "experiments/results" / (snapshots[part] + ".json")
        frozen[part] = json.loads(path.read_bytes())
        hashes.update(frozen[part]["data"])
    rows, actual = reader.examples(tuple(hashes)) if version == "current" else reader.examples()
    require(hashes == actual, "question digests differ from frozen comparison")
    require([r["id"] for r in rows] == [f"{prefix}{i:02}" for prefix in "".join(parts)
                                       for i in range(1, 41)], "incomplete or reordered population")
    receipt = {}
    policies = {"nearest": reader.nearby, "local": lambda cues: reader.nearby(cues, True),
                "symbolic": reader.bind}
    for seed, model in load_weights(assets, reader.tiny.WEIGHTS.stem, reader.tiny.Binder, receipt):
        policies[seed] = model.bind
    session = reader.Session(None)
    audit = diagnose(reader, rows, session, policies)
    stats = check_policies(reader, rows, session, policies, audit, frozen.get(version))
    if version == "current":
        replay_scale(assets, receipt)
    return {"reader_revision": VERSIONS[version], "device": "cpu", "torch": str(torch.__version__),
            "question_sha256_lf": hashes, "weights": receipt, "token_ids": reader.tiny.ID,
            "checked_against": snapshots.get(version), "scale_dialogue_replayed": version == "current",
            "history": [], "confirmation_turns": 0,
            "formulas": {k: {"statement": law.statement_id, "inputs": law.inputs,
                              "classes": law.classes, "conditions": law.conditions}
                         for k, law in session.library.items()},
            "policies": stats, **audit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", choices=VERSIONS)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--assets", type=Path, default=ROOT / "experiments/results")
    parser.add_argument("--write", action="store_true", help="create a new report instead of verifying")
    args = parser.parse_args()
    result = run(args.version, args.source.resolve(), args.assets)
    path = ROOT / "experiments/results" / f"visibility_{args.version}.json"
    print(json.dumps(result["counts"], indent=2))
    if args.write:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(result, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    else:
        saved = json.loads(path.read_bytes())
        if saved["torch"] != result["torch"]:
            print(f"PyTorch {result['torch']} replaying {saved['torch']} evidence")
        saved["torch"] = result["torch"]
        require(json.loads(json.dumps(result)) == saved, f"replay differs from {path.name}")
        print(f"{path.name} matches")


if __name__ == "__main__":
    main()
