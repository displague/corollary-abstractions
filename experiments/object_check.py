"""Replay the frozen policy, test a stricter inventory check, and compare paired outcomes."""

import argparse
from collections import Counter
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from concept_reader import Composed
from object_reader import DIRECTORY
from object_roles import register
from object_trial import (CASES, OLD, REPORT, TERMS, challenges, evaluate, install, positive,
                          probes, session, snapshot, status)
from reader_registry import Evidence, Limits, Registry
from relation_reader import Panel
from relations import Inventory

FOLLOWUP = DIRECTORY.parent / "object_followup.json"
RESULT = DIRECTORY.parent / "object_check.json"


def challenge(base, rules, reader, row, timings=None):
    chat = session(base, rules, objects=reader)
    name, unit = row["name"], row["unit"]
    install(chat, dict(name=name, unit=unit, label="category", op="full", limit=None, capacity=10,
                       turns=[f"A {name} holds ten {unit}.", f"A full {name} is a category."]))
    store = chat.concepts
    store.relations.record(store.records, store.records[name], store.relations.for_name(name),
                           (2, 10, 7), f"My {name}s contain 2, 10 and 7 {unit}.")
    before = snapshot(chat)
    start = perf_counter()
    response = chat.reply(row["turn"])
    if timings is not None:
        timings.append(1000*(perf_counter() - start))
    store = chat.concepts
    current = store.relations.inventory.get(name)
    if current != Inventory(tuple(row["values"]), row["turn"]):
        return dict(status="miss" if before == snapshot(chat) else "wrong", reply=response)
    verdict, = store.relations.last
    assert verdict.matches == tuple(i for i, v in enumerate(row["values"], 1) if v == 10)
    return dict(status="correct", reply=response)


def run():
    root = DIRECTORY.parent
    records = json.loads(REPORT.read_bytes())
    expected = records["scores"]["guarded"]
    for filename, digest in records["hashes"].items():
        folder = ("concept-readers" if filename.startswith("replay-") else
                  "grammar-relations" if filename.startswith("ordered-") else "object-readers")
        if hashlib.sha256((root/folder/filename).read_bytes()).hexdigest() != digest:
            raise ValueError("Use the original checkpoints")
    fresh = json.loads(CASES.read_bytes())
    old = json.loads(OLD.read_bytes())
    followup = json.loads(FOLLOWUP.read_bytes())
    if len(followup) != 16:
        raise ValueError("Expected 16 new inventory reports")
    base = Composed(root/"concept-readers", "replay")
    rules = Panel(root/"grammar-relations")
    terms = {f"{k}/{i}": case for path in (TERMS, TERMS.with_name("concept_more.json"))
             for k, g in json.loads(path.read_bytes()).items() for i, case in enumerate(g)}
    registry = Registry()
    register(registry, root, default="guarded")
    evidence, report = [], {}
    for arm in ("guarded", "checked"):
        model = registry.bind("objects", 1, name=arm).load()
        if model is None:
            raise ValueError("Object model unavailable")
        cases, _ = evaluate(base, rules, terms, False, objects=model)
        if cases != expected["retention"] or probes(base, rules, model) != expected["uncertain"]:
            raise AssertionError("Definition results changed")
        for key, groups, source in (("development", "ab", old), ("fresh", "ef", fresh)):
            scripts = {f"{k}{i+1}": c for k in groups for i, c in enumerate(source[k])}
            positives = {k: c for k, c in scripts.items() if len(c["turns"]) == 3}
            neg = {k: c for k, c in scripts.items() if len(c["turns"]) == 2}
            risk = challenges(base, rules, model, neg, source.get("g", []))
            if risk != expected[key]["challenges"]:
                raise AssertionError("Negative outcomes changed")
            rows = json.loads(json.dumps(positive(base, rules, model, positives)["rows"]))
            for i, p in rows.items():
                previous = expected[key]["rows"][i].copy()
                original = previous.pop("supplied")
                current = p.pop("supplied")
                if previous != p or (arm == "guarded" and original != current):
                    raise AssertionError(f"Changed dialogue {i}")
                cases[i] = "complete" if p["complete"] else "partial"
                cases[i+"/setup"] = status(current and current["correct"], current)
                if original and original["correct"] and cases[i+"/setup"] != "correct":
                    raise AssertionError(f"Lost an application on {i}")
        rows = [challenge(base, rules, model, c) for c in followup]
        timings = []
        for _ in range(5):
            if rows != [challenge(base, rules, model, c, timings) for c in followup]:
                raise AssertionError("Unstable follow-up")
        ms = quantiles(timings, n=20, method="inclusive")[-1]
        report[arm] = {"h": rows, "supplied": {k: v for k, v in cases.items() if k.endswith("/setup")}}
        cases.update({f"h{i+1}": p["status"] for i, p in enumerate(rows)})
        panel = model.reader if arm == "checked" else model
        size = sum(p.numel() for m in panel.models for p in m.parameters())
        evidence.append(Evidence("objects", 1, arm, size, ms, cases))
        print(arm, "p95 ms", round(ms, 2), "H", Counter(p["status"] for p in rows),
              "supplied", Counter(report[arm]["supplied"].values()), flush=True)
    decision = registry.replace("objects", *evidence, Limits(250000, 25))
    print(decision)
    if not decision.accepted or not registry.rollback("objects"):
        raise AssertionError("New validation policy rejected or rollback failed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        encoded = json.dumps(run(), indent=2, sort_keys=True) + "\n"
    if args.write:
        with RESULT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and RESULT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Validation results changed")


if __name__ == "__main__":
    main()
