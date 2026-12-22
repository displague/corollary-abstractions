"""Replay pre-0052 cases against the three panels, retaining paired outcomes."""

import argparse
from contextlib import contextmanager
import json
from unittest.mock import patch

import torch

import dissent_gate as gate
import report_trial
import stance_collisions as ar
import stance_reader
from dispute_trial import (CASES as FIRST, DEFAULT_FLAGS, REPORTS, ROOT, SEEDS, Claims, Complete,
                           Composed, Guarded, Rules, compare, evaluate_cases, factory, models,
                           retained, state)
from edit_trial import digest
from reader_registry import Registry

OUTPUT = ROOT/"stance_history.json"


@contextmanager
def offline():
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        yield


@contextmanager
def readers(arms=stance_reader.ARMS):
    hashes, frozen, teacher = models()
    if hashes != json.loads(gate.REPORT.read_bytes())["hashes"]:
        raise ValueError("Changed dependencies")
    registry = Registry()
    registry.register("owners", 1, "full", lambda: frozen)
    stance_reader.register(registry, ROOT, arms=arms)
    panels = {"full": frozen}
    for arm in arms:
        for seed in SEEDS:
            path = stance_reader.DIRECTORY/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = digest(path)
        panel = registry.bind("owners", 1, name=arm).load()
        if not panel or any(m.vocab != frozen.models[0].vocab for m in panel.models):
            raise ValueError("Missing checkpoint or vocabulary changed")
        panels[arm] = panel
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims,
                 report_vocabulary=teacher)
    nets = [m for p in (base, rules, guard, claims, teacher, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    yield hashes, registry, panels, prior
    if before != [state(m) for m in nets]:
        raise AssertionError("Inference changed weights")


def reports(prior, model):
    results = report_trial.fresh(prior, model, json.loads(REPORTS.read_bytes()), retain=True, detailed=True)
    rows = {}
    for name, group in results.items():
        for i, family in enumerate(group["rows"], 1):
            for j, step in enumerate(family):
                live = step["live"]
                writes = [str(k) for k, row in live["errors"].items() if row["unauthorized"]]
                if step["empty_write"]:
                    writes.append("empty")
                if step["known"]["write"]:
                    writes.append("known")
                rows[f"{name}{i}/{j}"] = dict(complete=live["complete"], answers=live["answers"],
                                             pairs=[step["precise"]], writes=writes)
    return rows


def disputes(make, panel, path, flags):
    groups = json.loads(path.read_bytes())
    data, _ = evaluate_cases(make, panel, groups, True, flags)
    # Preserve paired checks including losses on successful answers inside failed sessions.
    for group in data.values():
        for family in group["rows"]:
            for row in family.values():
                for step in row["steps"]:
                    del step["row"]
    return data


def diagnose(make, model):
    rows = []
    for case in json.loads(ar.CASES.read_bytes()):
        a, b = [ar.test_turn(make, model, target, False) for target in ar.targets(case)]
        rows.append(dict(positive=a["ok"], contrast=b["ok"], write=b["write"]))
    return dict(rows=rows, pairs=sum(r["positive"] and r["contrast"] for r in rows),
                unauthorized=sum(r["write"] for r in rows))


def differences(before, after):
    failures = gate.regressions(before, after)
    changes = compare(before["second"], after["second"])
    for key, values in changes.items():
        if key != "gained_complete":
            failures.extend(f"{key}/{v}" for v in values)
    for field in ("first", "second"):
        for name, group in before[field].items():
            for i, old in enumerate(group["rows"]):
                new = after[field][name]["rows"][i]
                for role in ("reported", "reversed"):
                    if old[role]["intervention"] and not new[role]["intervention"]:
                        failures.append(f"{name}{i+1}/lost_{role}")
    return failures


def run(arms=stance_reader.ARMS):
    with readers(arms) as (hashes, _, panels, prior):
        results = {}
        for arm, panel in panels.items():
            make = factory(prior, panel)
            early = retained(make)
            old = dict(**gate.old_edits(make, panel, detailed=True),
                       **gate.prior_lessons(make, panel, prior["report_vocabulary"], detailed=True),
                       **reports(prior, panel))
            first = disputes(make, panel, FIRST, DEFAULT_FLAGS)
            second = disputes(make, panel, gate.CASES, gate.FLAGS)
            # The full AH/AI and AJ/AK scripts above include the five missed edits.
            data = dict(retained=early, development=old, first=first, second=second, missed={})
            results[arm] = data
            data["failures"] = differences(results["full"], data)
            data["ar"] = diagnose(make, panel)
            print(arm, "earlier failures", len(data["failures"]), data["failures"][:5],
                  "AR pairs", data["ar"]["pairs"], "AR writes", data["ar"]["unauthorized"], flush=True)
        for data in results.values():
            for field in ("first", "second"):
                data[field] = {name: g["stats"] for name, g in data[field].items()}
        return dict(hashes=hashes, results=results)


def persist(result, path, write):
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if write:
        with path.open("xb") as f:
            f.write(encoded.encode())
    elif path.read_text(encoding="utf-8") != encoded:
        raise SystemExit(f"Changed evidence in {path.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(), OUTPUT, args.write)


if __name__ == "__main__":
    main()
