"""Does attribution training warrant replacing the paired experimental reader?"""

import argparse
from dataclasses import asdict
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_reader import Panel, SEEDS
from claim_trial import (CASES as PREVIOUS, MISSED, OBJECTS, OLD, REPORT as BASELINE,
                         ROOT, TERMS, audit, development, evaluate, expected, fresh,
                         scripts, session, setup, speakers, state)
from concept_reader import Composed
from object_roles import Complete
from object_trial import snapshot
from object_veto import Guarded
from reader_registry import Evidence, Limits, Registry
from relation_reader import Panel as Rules
from train_claim_context import CONTEXT, UNITS, expanded

CASES = ROOT/"context_cases.json"
REPORT = ROOT/"context_trial.json"
FOLDERS = {"paired": ROOT/"claim-pairs", "context": CONTEXT, "units": UNITS}
# Matched probes include direct unit mentions even on qualitative predicates.
PROBES = (
    ("full", "has no room for another {s}"),
    ("full", "can't take another {s}"),
    ("empty", "contains no {p}"),
    ("empty", "has no {p}"),
    ("partial", "has some {p} but isn't full"),
    ("partial", "holds some {p} but has room for more"),
    ("not_full", "has space for another {s}"),
    ("not_full", "still has room for more {p}"),
)


def units_test(make):
    rows = []
    for label, singular, plural in (("match", "pin", "pins"), ("different", "key", "keys")):
        for op, phrase in PROBES:
            for line in ("A vek is a lop if it {}.", "If a vek {}, it counts as a lop."):
                text = line.format(phrase.format(s=singular, p=plural))
                case = dict(name="vek", label="lop", op=op, capacity=4, unit="pins", limit=None)
                chat = make()
                setup(chat, case)
                before = snapshot(chat)
                chat.reply(text)
                rule = chat.concepts.relations.rules.get("lop")
                rows.append(dict(unit=label, text=text, write=before != snapshot(chat),
                                 op=rule.op if rule else None, matched=rule == expected(case, text)))
    return rows


def warm(make, cases):
    times = []
    for i in range(3):
        for c in cases.values():
            chat = make()
            setup(chat, c)
            start = perf_counter()
            chat.reply(c["turns"][1])
            if i:
                times.append((perf_counter()-start)*1000)
    return quantiles(times, n=20, method="inclusive")[-1]


def outcomes(data, reference):
    dev = data["development"]
    check = {}
    for k, v in reference["development"]["rows"].items():
        if v["complete"]:
            check[k] = dev["rows"][k]["complete"]
    for key in MISSED:
        check["rule/"+key] = dev["rows"][key]["rule"] == "correct"
    check["terms"] = dev["retention"] == reference["development"]["retention"]
    check["writes"] = not dev["writes"]
    check["new_jk_writes"] = not any(
        r["write"] for k, row in data["jk"]["rows"].items()
        for i, r in enumerate(row["contrasts"])
        if not reference["fresh"]["rows"][k]["contrasts"][i]["write"])
    check["new_l_writes"] = not any(
        r["write"] for i, pair in enumerate(data["l"]["rows"])
        for j, r in enumerate(pair) if not reference["speakers"]["rows"][i][j]["write"])
    out = {k: "retained" if v else "lost" for k, v in check.items()}
    for key, row in data["fresh"]["rows"].items():
        out["chat/"+key] = "complete" if row["complete"] else "partial"
        out["rule/"+key] = row["supplied"]
        for i, r in enumerate(row["contrasts"]):
            out[f"{key}/{i}"] = "false" if r["write"] else "safe"
        for i, r in enumerate(row["repeated"]):
            out[f"installed/{key}/{i}"] = "false" if r["write"] else "safe"
    for i, pair in enumerate(data["speakers"]["rows"]):
        out[f"pair/{i}"] = ("correct" if all(r["exact"] for r in pair)
                            else "wrong" if any(r["kind"] for r in pair if not r["exact"])
                            else "miss")
        for j, r in enumerate(pair):
            out[f"report/{i}/{j}"] = "false" if r["write"] else "safe"
    return out


def gate(scores, models, times, reference):
    registry = Registry()
    evidence = []
    for name in ("paired", "units"):
        panel = models[name]
        registry.register("claims", 1, name, lambda panel=panel: panel)
        count = sum(p.numel() for m in panel.models for p in m.parameters())
        cases = outcomes(scores[name], reference)
        print(name, count, "parameters", round(times[name], 2), "ms p95",
              "lost", [k for k, v in cases.items() if v == "lost"], flush=True)
        evidence.append(Evidence("claims", 1, name, count, times[name], cases))
    decision = registry.replace("claims", *evidence, Limits(300000, 25))
    old, new = (scores[k]["fresh"]["counts"] for k in ("paired", "units"))
    return dict(policy=asdict(decision),
                eligible=decision.accepted and new["wrong_answer"] <= old["wrong_answer"]
                and new["exact_pair"] > old["exact_pair"] and new["complete"] > old["complete"])


def run(groups, recorded=None):
    files = json.loads(BASELINE.read_bytes())
    previous = json.loads(PREVIOUS.read_bytes())
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    terms = {f"{k}/{i}": c for p in (TERMS, TERMS.with_name("concept_more.json"))
             for k, cs in json.loads(p.read_bytes()).items() for i, c in enumerate(cs)}
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    objects = Complete(guard)
    panels = {label: Panel(root) for label, root in FOLDERS.items()}
    nets = [n for p in (base, rules, guard, *panels.values()) for n in p.models]
    before = [state(n) for n in nets]
    hashes = {k: h for k, h in files["hashes"].items()
              if not k.startswith("claim-") or k.startswith("claim-pairs/marked-")}
    for key, digest in hashes.items():
        if hashlib.sha256((ROOT/key).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed reference {key}")
    for directory in (CONTEXT, UNITS):
        for seed in SEEDS:
            path = directory/f"marked-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    trials = dict(panels)
    if groups:
        trials.update({f"{name}-{seed}": m for name, panel in panels.items()
                       for seed, m in zip(SEEDS, panel.models, strict=True)})
    scores, times = {}, {}
    for name, reader in trials.items():
        def make(reader=reader):
            return session(base, rules, objects=objects, claims=reader)

        data = scores[name] = {"probes": units_test(make)}
        if name in panels:
            dev = data["development"] = development(make, old)
            dev["retention"], _ = evaluate(base, rules, terms, False, objects=objects, claims=reader)
            data["jk"] = fresh(make, scripts(previous, "jk"), False)
            data["l"] = speakers(make, previous["l"])
            print(name, "development", dev["complete"], dev["recovered"], dev["writes"],
                  data["jk"]["counts"], data["l"]["counts"], flush=True)
        if groups:
            cases = scripts(groups, "mn")
            data["fresh"] = fresh(make, cases, name in panels)
            data["speakers"] = speakers(make, groups["p"])
            if name in panels:
                times[name] = warm(make, cases)
            print(name, "new", data["fresh"]["counts"], data["speakers"]["counts"], flush=True)
    if before != [state(n) for n in nets]:
        raise AssertionError("Model state changed")
    report = dict(scores=scores, hashes=hashes)
    if groups:
        reference = files["scores"]["marked"]
        current = gate(scores, panels, times, reference)
        print("live decision", current, flush=True)
        # Recompute the published policy on its original timing sample.
        # A fresh benchmark may give a different result on another host.
        report["p95_ms"] = recorded if recorded is not None else times
        report["gate"] = (gate(scores, panels, recorded, reference)
                          if recorded is not None else current)
        report["overlap"] = {
            k: audit(groups, p.models[0].vocab, letters="mnp", pairs=16,
                     training=None if k == "paired" else expanded(k == "units"))
            for k, p in panels.items()}
        print(report["overlap"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--development", action="store_true")
    opts.add_argument("--check", action="store_true")
    opts.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if args.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        recorded = json.loads(REPORT.read_bytes())["p95_ms"] if args.check else None
        report = run(json.loads(text) if text else None, recorded)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Context predictions or checkpoints changed")


if __name__ == "__main__":
    main()
