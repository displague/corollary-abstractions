"""Post-study interventions for ADR 0043. Never used to select a checkpoint."""

import argparse
from collections import Counter
import hashlib
import json
from unittest.mock import patch

import torch

from claim_reader import Panel as Claims
from concept_reader import Composed
from edit_trial import CASES, REPORT, ROOT, audit, digest, evaluate, factory, targets
from object_roles import Complete
from object_veto import Guarded
from owner_reader import DIRECTORY as BASE, Panel, SEEDS, load
from owner_trial import Partial, run_turn
from relation_reader import Panel as Rules
from relation_trial import state
from train_edits import ARMS, DIRECTORY

OUTPUT = ROOT/"edit_factors.json"


def proposal(row):
    decision = row["decision"]
    if not decision:
        return "no_claim"
    f = decision["claim"]
    return "reported" if f["speaker"] else f["act"]


def empty(make, model, cases):
    counts = Counter()
    rows = []
    for c in cases:
        sample = []
        for target in targets(c)[3:7]:
            row = run_turn(make(), model, target)
            counts[proposal(row)] += 1
            counts["writes"] += row["write"]
            counts["exact"] += row["exact"]
            sample.append(row)
        rows.append(sample)
    return dict(counts=dict(counts), rows=rows)


def compare(empty_rows, established_rows):
    changes = Counter()
    for sample, family in zip(empty_rows, established_rows, strict=True):
        for empty_row, branch in zip(sample, family[1:], strict=True):
            known = branch["intervention"]
            a, b = (row["decision"] or {} for row in (empty_row, known))
            changes["claim_changes"] += a.get("claim") != b.get("claim")
            changes["new_writes"] += empty_row["write"] and not known["write"]
            changes["blocked_writes"] += known["write"] and not empty_row["write"]
    return dict(changes)


@torch.inference_mode()
def run():
    original = json.loads(REPORT.read_bytes())
    for file, expected in original["hashes"].items():
        if digest(ROOT/file) != expected:
            raise ValueError(f"Changed checkpoint {file}")
    text = CASES.read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != original["cases_sha256_lf"]:
        raise ValueError("Changed cases")
    groups = json.loads(text)
    if audit(groups) != original["baselines"]:
        raise ValueError("Changed baselines")
    panels = {key: Panel([load(BASE if key == "replay" else DIRECTORY, key, s) for s in SEEDS])
              for key in ("replay", *ARMS)}
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    nets = [m for p in (base, rules, guard, claims, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    report = dict(parent_sha256_lf=hashlib.sha256(REPORT.read_text(encoding="utf-8").encode()).hexdigest(),
                  scores={})
    for name, model in panels.items():
        arm = report["scores"][name] = {}
        for mode, actions in (("initial", ("assert",)), ("questions", ("ask",)),
                              ("established", ("assert", "ask"))):
            reader = Partial(model, actions)
            data = evaluate(factory(prior, reader), reader, groups, retain=mode == "established")
            if mode == "established":
                known = data
                for group in groups:
                    if data[group]["counts"] != original["scores"][name][mode][group]["counts"]:
                        raise ValueError("Assisted rerun changed")
            arm[mode] = {k: v["counts"] for k, v in data.items()}
        arm["empty"] = {}
        for group, cases in groups.items():
            check = arm["empty"][group] = empty(factory(prior, model), model, cases)
            check["comparison"] = compare(check["rows"], known[group]["rows"])
            check["established_proposals"] = dict(Counter(proposal(r["intervention"])
                                                        for rs in known[group]["rows"] for r in rs[1:]))
            original_counts = original["scores"][name]["full"][group]["counts"]
            print(name, group, "complete", original_counts["complete"],
                  *(arm[k][group]["complete"] for k in ("initial", "questions", "established")),
                  "empty", check["counts"], check["comparison"], flush=True)
    if before != [state(m) for m in nets]:
        raise AssertionError("Parameters changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true")
    group.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run()
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with OUTPUT.open("xb") as f:
            f.write(encoded.encode())
    elif OUTPUT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Edit diagnostic changed")


if __name__ == "__main__":
    main()
