"""One unassisted turn per row, reporting exact interpretations and negative controls."""

from __future__ import annotations

import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import statistics
import time

import torch

import natural_model as tiny
from natural_language import scan
from natural_rules import bind
from scale_chat import Session, calculate
from scale_reader import Clarify, Reading

HERE = Path(__file__).resolve().parent
FILES = ("natural_c.json",)


def nearby(tokens, local=False):
    """The previous local voice/negation heuristic, given the shared target."""
    nouns = [i for i, t in enumerate(tokens) if t == "Q"]
    links = {}
    for i, t in enumerate(tokens):
        if t not in tiny.OPS:
            continue
        candidates = nouns
        if local:
            left = t in ("S", "P")
            candidates = [j for j in nouns if (j < i) == left] or nouns
        j = min(candidates, key=lambda k: abs(k-i))
        if local and {"NOT", "DROP", "INSTEAD"}.intersection(tokens[max(0, min(i,j)-2):min(i,j)]):
            continue
        links[i] = j
    return links


def examples(files=FILES):
    rows, hashes = [], {}
    for path in (HERE / name for name in files):
        raw = path.read_bytes().replace(b"\r\n", b"\n")
        batch = json.loads(raw)
        hashes[path.name] = sha256(raw).hexdigest()
        if Counter(r["kind"] for r in batch) != {"plain": 16, "scope": 16, "unclear": 8}:
            raise ValueError(f"unexpected composition in {path.name}")
        for i, row in enumerate(batch, start=1):
            if bool(row["changes"]) == (row["kind"] == "unclear"):
                raise ValueError(f"invalid label in {path.name} row {i}")
            rows.append(dict(row, id=f"{path.stem[-1]}{i:02}"))
    if len({row["question"] for row in rows}) != len(rows):
        raise ValueError("duplicate questions")
    return rows, hashes


def evaluate(policy, rows, seen, session):
    result = {}
    for row in rows:
        question = None
        gold = {k: Fraction(v) for k,v in row["changes"].items()}
        try:
            question = scan(row["question"], session.lexicon, session.library)
            reading = question.reading(policy(question.tokens))
            steps = calculate(reading, session.library)
        except Clarify as e:
            record = {"outcome": "miss" if gold else "decline", "reason": str(e)}
        else:
            ok = reading.output == row["output"] and reading.changes == gold
            record = {"outcome": "correct" if ok else "wrong", "output": reading.output,
                      "changes": {k: str(v) for k,v in reading.changes.items()},
                      "result": str(steps[-1].factor)}
        record["mask"] = ("unread" if question is None else
                          "seen" if question.tokens in seen else "unseen")
        result[row["id"]] = record
    return result


def summarize(rows, scores):
    def breakdown(selection):
        return dict(Counter(scores[r["id"]]["outcome"] for r in selection))
    summary = {"total": breakdown(rows)}
    for kind in ("scope", "plain", "unclear"):
        group = [r for r in rows if r["kind"] == kind]
        summary[kind] = breakdown(group)
        summary[kind+"_unseen"] = breakdown(r for r in group if scores[r["id"]]["mask"] == "unseen")
        if kind == "scope":
            summary["pairs_correct"] = sum(
                all(scores[r["id"]]["outcome"] == "correct" for r in group[i:i+2])
                for i in range(0, len(group), 2))
    return summary


def timed(policy, rows, session):
    """Warm, serial CPU. Includes scan, proposal and exact execution, no training or UI."""
    times = []
    for _ in range(4):
        for row in rows:
            start = time.perf_counter_ns()
            try:
                question = scan(row["question"], session.lexicon, session.library)
                calculate(question.reading(policy(question.tokens)), session.library)
            except Clarify:
                pass
            if _:
                times.append((time.perf_counter_ns()-start)/1e6)
    return {"p50_ms": round(statistics.median(times), 3),
            "p95_ms": round(statistics.quantiles(times, n=20)[18], 3)}


def conservative(rows, model_rows, rule_rows):
    combined = {}
    negatives = {r["id"] for r in rows if r["kind"] == "unclear"}
    for key, answer in model_rows.items():
        rule = rule_rows[key]
        choices = [r for r in (answer, rule) if "changes" in r]
        if len(choices) == 2 and answer["changes"] == rule["changes"]:
            combined[key] = answer
        else:
            combined[key] = {"outcome": "decline" if key in negatives else "miss",
                             "mask": answer["mask"], "clarify": bool(choices)}
    return combined


def paired_answers(rows, policies):
    """Separate one-run differences from those repeated across all training seeds."""
    wins, losses, isolated = [], [], {}
    for row in rows:
        if not row["changes"]:
            continue
        key = row["id"]
        def correct(name):
            return policies[str(name)]["rows"][key]["outcome"] == "correct"
        learned = [seed for seed in tiny.SEEDS if correct(seed)]
        if correct("symbolic"):
            if not learned:
                losses.append(key)
        elif len(learned) == len(tiny.SEEDS):
            wins.append(key)
        elif learned:
            isolated[key] = learned
    return wins, losses, isolated


def show_saved():
    """Inspect the original item-level differences without retraining."""
    for filename, files in (("natural_first", ("natural_a.json", "natural_b.json")),
                            ("natural_transfer", FILES)):
        report = json.loads((HERE / "results" / (filename + ".json")).read_text(encoding="utf-8"))
        rows, hashes = examples(files)
        if hashes != report["data"]:
            raise ValueError("Question files do not match the recorded scores")
        policies = report["policies"]
        print(f"\n{filename}  |  {len(rows)} questions, frozen before chat fixes")
        print("Reader     Correct   Wrong   Missed   Clarified unclear")
        for name, policy in policies.items():
            c = policy["summary"]["total"]
            print(f"{name:10} {c.get('correct',0):7} {c.get('wrong',0):7} "
                  f"{c.get('miss',0):8} {c.get('decline',0):19}")
        wins, losses, isolated = paired_answers(rows, policies)
        print(f"Direct answers on {sum(bool(r['changes']) for r in rows)} solvable questions")
        print("  All tiny runs right, symbolic did not solve:", ", ".join(wins) or "none")
        print("  Symbolic right, no tiny run solved:", ", ".join(losses) or "none")
        print("  Some tiny runs right, symbolic did not solve:", ", ".join(
            f"{key} (seed {'/'.join(map(str, seeds))})" for key, seeds in isolated.items()) or "none")
        print("Differences against the symbolic reader")
        for row in rows:
            k = row["id"]
            baseline = policies["symbolic"]["rows"][k]["outcome"]
            outcomes = [f"{seed} {outcome}" for seed in tiny.SEEDS
                        if (outcome := policies[str(seed)]["rows"][k]["outcome"]) != baseline]
            if outcomes:
                print(f"  {k}  {row['question']}\n       Rules {baseline}, " + ", ".join(outcomes))
                if k in isolated or k in wins or k in losses:
                    print("       Positional controls: " + ", ".join(
                        f"{name} {policies[name]['rows'][k]['outcome']}" for name in ("nearest", "local")))
                if row["changes"]:
                    gold = ", ".join(f"{key} × {v}" for key, v in row["changes"].items())
                    print(f"       Expected {row['output']} from {gold}")
                else:
                    print("       Expected a clarification")


def run(device, report, development=False):
    rows, hashes = examples(("natural_a.json", "natural_b.json") if development else FILES)
    session = Session(None)
    train = tiny.data()
    results = {"data": hashes, "training_inputs": len(train), "torch": str(torch.__version__),
               "fit_device": device, "parameters": sum(p.numel() for p in tiny.Binder().parameters()),
               "policies": {}}

    def measure(name, policy):
        scores = evaluate(policy, rows, train, session)
        summary = summarize(rows, scores)
        print(name, summary, flush=True)
        results["policies"][name] = {"summary": summary, "rows": scores}

    measure("nearest", nearby)
    measure("local", lambda x: nearby(x, True))
    measure("symbolic", bind)
    results["oracle"] = {}
    for r in rows:
        if r["changes"]:
            oracle = Reading(r["output"], {k: Fraction(v) for k,v in r["changes"].items()})
            results["oracle"][r["id"]] = str(calculate(oracle, session.library)[-1].factor)
    for seed in tiny.SEEDS:
        model = tiny.train(seed, train, device)
        measure(str(seed), model.bind)
        combined = conservative(rows, results["policies"][str(seed)]["rows"],
                                results["policies"]["symbolic"]["rows"])
        results["policies"][str(seed)]["agreement"] = summarize(rows, combined)
        if seed == tiny.SEEDS[0]:
            tiny.WEIGHTS.parent.mkdir(exist_ok=True, parents=True)
            torch.save(model.state_dict(), tiny.WEIGHTS)
            print("Warm CPU latency", {"symbolic": timed(bind, rows, session),
                                       "reader": timed(model.bind, rows, session)}, flush=True)
    for group in ("total", "plain", "scope", "scope_unseen"):
        def rank(name):
            s = results["policies"][name]["summary"][group]
            return (s.get("correct", 0), -s.get("wrong", 0))
        best = max(("symbolic", "local", "nearest"), key=rank)
        baseline = results["policies"][best]["rows"]
        for seed in tiny.SEEDS:
            entry = results["policies"][str(seed)]
            wins, losses = [], []
            for row in rows:
                key = row["id"]
                if group != "total" and not group.startswith(row["kind"]):
                    continue
                if group.endswith("_unseen") and baseline[key]["mask"] != "unseen":
                    continue
                good = entry["rows"][key]["outcome"] == "correct"
                other = baseline[key]["outcome"] == "correct"
                if good != other:
                    (wins if good else losses).append(key)
            entry.setdefault("paired", {})[group] = {"against": best, "wins": wins, "losses": losses}
    report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--report", type=Path, help="train and save a new run here")
    actions.add_argument("--show", action="store_true", help="read both frozen comparisons")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    if args.show:
        show_saved()
    else:
        run(args.device, args.report, args.development)
