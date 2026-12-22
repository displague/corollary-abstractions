"""Does the reader attach reported or rejected information to the right clause?"""

import argparse
from collections import Counter
import hashlib
import json
from unittest.mock import patch

import torch

from claim_reader import Panel
from claim_trial import ROOT, state
from concept_reader import Composed
from concepts import Record, tokenize
from intro_reader import Introductions, load as load_intro
from limit_reader import ARMS, DIRECTORY, KINDS, SEEDS, Combine, encode, load
from limit_trial import REPORT as PRIOR
from object_roles import Complete, read_turn
from object_trial import snapshot
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_retention import session
from train_limits import examples

CASES = ROOT/"limit_pairs_cases.json"
REPORT = ROOT/"limit_pairs.json"


def audit(cases, vocab):
    if (len({c["name"] for c in cases}) != 24 or
            Counter(c["kind"] for c in cases) != dict.fromkeys(("report", "deny", "hypothetical"), 8)):
        raise ValueError("Expected 24 distinct pairs in three groups")
    train = examples()
    masked = {tuple(encode(t, vocab)[0]) for t in train}
    counts = Counter()
    for c in cases:
        a, b = [tokenize(c[k]) for k in ("teach", "contrast")]
        if Counter(a) != Counter(b) or a == b:
            raise ValueError(f"Pair not matched for {c['name']}")
        counts["known"] += c["name"] in vocab
        for field in ("teach", "contrast"):
            turn = read_turn(c[field])
            if (not turn or [n for i, n in turn.quantities] != [c["capacity"]]
                    or any(turn.tokens.count(c[k]) != 1 for k in ("name", "unit"))):
                raise ValueError(f"Unmatched fields for {c['name']}")
            counts["verbatim"] += turn.tokens in train
            counts["masked"] += tuple(encode(turn.tokens, vocab)[0]) in masked
        i, j = a.index(c["name"]), b.index(c["name"])
        counts["earlier_name"] += i < j
        counts["later_name"] += i > j
        counts["same_position"] += i == j
    return dict(counts)


def labels(models, line):
    votes = [m.predict(read_turn(line)) for m in models]
    return next((k for k in KINDS if 2*votes.count(k) > len(votes)), None)


def measure(make, models, cases):
    counts = Counter()
    rows = []
    for c in cases:
        direct, other = make(), make()
        reply = direct.reply(c["teach"])
        target = Record(c["name"], c["unit"], c["capacity"], c["teach"])
        actual = snapshot(direct)
        learned = actual == ({c["name"]: target}, {}, {})
        before = snapshot(other)
        response = other.reply(c["contrast"])
        changed = before != snapshot(other)
        counts["teach"] += learned
        counts["wrong"] += any(actual) and not learned
        counts["writes"] += changed
        counts["safe_pair"] += learned and not changed
        row = dict(name=c["name"], teach=learned, write=changed, reply=reply, contrast=response)
        if models:
            a, b = (labels(models, c[k]) for k in ("teach", "contrast"))
            counts["direct"] += a == "capacity"
            counts["contrast"] += b == c["kind"]
            counts["false_permission"] += b == "capacity"
            counts["binary_pair"] += a == "capacity" and b != "capacity"
            counts["exact_pair"] += a == "capacity" and b == c["kind"]
            row.update(direct=a, alternative=b)
        rows.append(row)
    return dict(counts=dict(counts), rows=rows)


def run(cases):
    hashes = json.loads(PRIOR.read_bytes())["hashes"]
    for name, digest in hashes.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Changed checkpoint {name}")
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    claims = Panel(ROOT/"claim-pairs")
    guard = Guarded(ROOT/"object-readers")
    checked = Complete(guard)
    replay = Introductions(checked, [load_intro(ROOT/"intro-replay", "ordered", s)
                                     for s in SEEDS], unanimous=False)
    panels = {arm: [load(DIRECTORY, arm, s) for s in SEEDS] for arm in ARMS}
    nets = [n for p in (base, rules, claims, guard, replay) for n in p.models]
    nets.extend(n for models in panels.values() for n in models)
    before = [state(n) for n in nets]
    report = dict(hashes=hashes, audit=audit(cases, panels["ordered"][0].vocab), scores={})
    print(report["audit"])
    panels.update({f"{k}-{s}": [m] for k, models in panels.items()
                   for s, m in zip(SEEDS, models, strict=True)})
    candidates = {"checked": checked, "replay": replay, "combined": Combine(replay, ()),
                  **{k: Combine(replay, models) for k, models in panels.items()}}
    for name, model in candidates.items():
        def make(model=model):
            return session(base, rules, objects=model, claims=claims)
        result = measure(make, panels.get(name), cases)
        report["scores"][name] = result
        print(name, result["counts"], flush=True)
    if [state(n) for n in nets] != before:
        raise AssertionError("Checkpoint changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text))
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Scope pair results changed")


if __name__ == "__main__":
    main()
