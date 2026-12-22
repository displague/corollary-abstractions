"""Frozen quantity attachment, permission and full offline dialogue."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from unittest.mock import patch

import torch

from claim_reader import Panel
from claim_trial import (OBJECTS, OLD, ROOT, TERMS, development, scripts, speakers, state)
from claim_context_trial import CASES as SWAPS
from concept_reader import Composed
from concepts import tokenize
from focus_reader import (DIRECTORY, SEEDS, Focused, encode, load, locate, project)
from intro_trial import Trace, study, timed
from limit_pairs import CASES as Z, labels, measure
from limit_reader import Combine, load as load_gate, reader as gates
from limit_trial import CASES as XY, REPORT as PRIOR, interference, isolate
from object_roles import Report, read_turn
from relation_reader import Panel as Rules
from relation_retention import evaluate, session
from relation_trial import check_case
from relation_types import CONDITIONS
from train_focus import examples

CASES = ROOT/"focus_cases.json"
REPORT = ROOT/"focus_trial.json"


def bounds(tokens, part):
    words = tokenize(part)
    starts = [i for i in range(len(tokens)) if tokens[i:i+len(words)] == words]
    if len(starts) != 1:
        raise ValueError("Missing or ambiguous annotated span")
    return starts[0], starts[0]+len(words)


def punctuation(turn):
    """Evaluation control only. Supply the sentence containing the sole amount."""
    tokens = turn.tokens
    if len(turn.quantities) != 1:
        return 0, len(tokens)
    i = turn.quantities[0][0]
    stops = [j+1 for j, w in enumerate(tokens) if w in (".", "?", "!")]
    return max([0]+[n for n in stops if n <= i]), min([len(tokens)]+[n for n in stops if n > i])


class Control:
    requires_approval = True

    def __init__(self, downstream, supplied=None):
        self.downstream = downstream
        self.supplied = supplied

    def classify(self, turn):
        if isinstance(turn, Report):
            return self.downstream.classify(turn)
        span = (punctuation(turn) if self.supplied is None
                else self.supplied.get(turn.tokens, (0, len(turn.tokens))))
        return project(turn, self.downstream, *span)


def audit(groups, vocab):
    if set(groups) != {"aa", "ab"}:
        raise ValueError("Unexpected study groups")
    train = examples()
    masked = {tuple(encode(t, vocab)[0]) for t in train}
    counts = Counter()
    supplied = {}
    for group, rows in groups.items():
        if (Counter(c["op"] for c in rows) != dict.fromkeys(CONDITIONS, 2)
                or Counter(c["kind"] for c in rows) != dict.fromkeys(("deny", "report", "hypothetical"), 6)):
            raise ValueError("Unexpected condition or contrast balance")
        for c in rows:
            check_case(c)
            if (len(c["turns"]) != 3 or len(set(c["values"])) != len(c["values"])
                    or 0 not in c["values"] or c["limit"] not in [None, *c["values"]]):
                raise ValueError(f"Unexpected inventory for {c['name']}")
            lines = (c["turns"][0], c["contrast"])
            a, b = map(tokenize, lines)
            if a == b or Counter(a) != Counter(b):
                raise ValueError(f"Not a matched pair for {c['name']}")
            counts["known_terms"] += sum(c[k] in vocab for k in ("name", "label"))
            for text, clause in zip(lines, c["focus"], strict=True):
                t = read_turn(text)
                if not t or [n for _, n in t.quantities] != [c["capacity"]]:
                    raise ValueError(f"Invalid matched quantity for {c['name']}")
                lo, hi = bounds(t.tokens, clause)
                if (not lo <= t.quantities[0][0] < hi or t.tokens in supplied
                        or any(t.tokens[lo:hi].count(c[k]) != 1 for k in ("name", "unit"))):
                    raise ValueError(f"Invalid annotated span for {c['name']}")
                supplied[t.tokens] = lo, hi
                counts["verbatim"] += t.tokens in train
                counts["masked"] += tuple(encode(t.tokens, vocab)[0]) in masked
                counts[group+"_punctuation"] += punctuation(t) == (lo, hi)
    return dict(counts), supplied


def attachment(models, cases):
    rows, counts = {}, Counter()
    for key, c in cases.items():
        turns = [read_turn(c[k]) for k in ("teach", "contrast")]
        a, b = [locate(t, models) for t in turns]
        rows[key] = dict(teach=asdict(a), contrast=asdict(b))
        counts["teach"] += a.kind == "capacity"
        counts["false_permission"] += b.kind == "capacity"
        counts["binary"] += a.kind == "capacity" and b.kind != "capacity"
        counts["exact"] += a.kind == "capacity" and b.kind == c["kind"]
        if "focus" in c:
            spans = [bounds(t.tokens, s) for t, s in zip(turns, c["focus"], strict=True)]
            hits = [(p.start, p.stop) == span for p, span in zip((a, b), spans, strict=True)]
            counts["boundaries"] += sum(hits)
            counts["both_boundaries"] += all(hits)
            counts["all"] += all(hits) and a.kind == "capacity" and b.kind == c["kind"]
    return dict(rows=rows, counts=dict(counts))


def earlier_attachment(models, cases):
    counts, rows = Counter(), {}
    for key, c in cases.items():
        a, b = [labels(models, c[k]) for k in ("teach", "contrast")]
        rows[key] = dict(teach=a, contrast=b)
        counts["teach"] += a == "capacity"
        counts["false_permission"] += b == "capacity"
        counts["binary"] += a == "capacity" and b != "capacity"
        counts["exact"] += a == "capacity" and b == c["kind"]
    return dict(rows=rows, counts=dict(counts))


def dependencies():
    used = json.loads(PRIOR.read_bytes())["hashes"]
    for name, digest in used.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checkpoint changed {name}")
    for seed in SEEDS:
        path = DIRECTORY/f"focus-{seed}.pt"
        used[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return used


def run(groups):
    report = dict(hashes=dependencies(), scores={})
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    claims = Panel(ROOT/"claim-pairs")
    gate = gates(ROOT, "ordered")
    bag = Combine(gate.replay, [load_gate(ROOT/"limits", "bag", s) for s in SEEDS])
    checked = gate.replay.inventory
    trained = [load(DIRECTORY, s) for s in SEEDS]
    panels = (base, rules, claims, checked.reader, gate.replay, gate, bag)
    nets = [m for p in panels for m in p.models] + trained
    before = [state(m) for m in nets]
    models = {"checked": checked, "whole": gate, "bag": bag, "sentence": Control(gate),
              "intent": Focused(Combine(gate.replay, ()), trained, crop=False),
              "span": Focused(gate, trained, check=False),
              "both": Focused(gate, trained)}
    z = json.loads(Z.read_bytes())
    dev = {c["name"]: c for c in z}
    report["z"] = attachment(trained, dev)
    print("Z scope", report["z"]["counts"], flush=True)
    previous = scripts(json.loads(XY.read_bytes()), "xy")
    swaps = json.loads(SWAPS.read_bytes())["p"]
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    terms = {f"{k}/{i}": c for path in (TERMS, TERMS.with_name("concept_more.json"))
             for k, cs in json.loads(path.read_bytes()).items() for i, c in enumerate(cs)}
    if groups:
        report["audit"], supplied = audit(groups, trained[0].vocab)
        print(report["audit"], flush=True)
        models["supplied"] = Control(gate, supplied)
        models.update({f"both-{s}": Focused(gate, [m])
                       for s, m in zip(SEEDS, trained, strict=True)})
        cases = {group: {f"{group}{i}": dict(c, teach=c["turns"][0],
                           contrasts=[dict(kind=c["kind"], text=c["contrast"])])
                         for i, c in enumerate(items, 1)} for group, items in groups.items()}
    for name, model in models.items():
        def make(model=model):
            trace = Trace(model)
            trace.requires_approval = getattr(model, "requires_approval", False)
            return session(base, rules, objects=trace, claims=claims), trace

        data = report["scores"][name] = {}
        if name in ("checked", "whole", "bag", "sentence", "intent", "span", "both"):
            result = data["z"] = measure(lambda: make()[0], None, z)
            print(name, "Z", result["counts"], flush=True)
        if name in ("checked", "whole", "both"):
            data["xy"] = study(make, previous)
            rec = data["old"] = development(lambda: make()[0], old)
            rec["retention"], _ = evaluate(base, rules, terms, False, objects=model,
                                           claims=claims, mark_missing=True)
            data["swaps"] = speakers(lambda: make()[0], swaps)
            print(name, "XY", data["xy"]["counts"], "old", rec["complete"], rec["recovered"],
                  rec["writes"], Counter(rec["retention"].values()), data["swaps"]["counts"], flush=True)
        if groups:
            for group, examples_ in cases.items():
                fresh = data[group] = study(make, examples_)
                if name in ("both", "whole", "checked", "span", "intent", "sentence", "supplied", "bag"):
                    fresh["writes"] = interference(make, examples_, fresh)
                if name.startswith("both"):
                    fresh["attachment"] = attachment(model.models, examples_)
                if name in ("bag", "whole"):
                    fresh["attachment"] = earlier_attachment(model.models, examples_)
                if name == "both":
                    fresh["isolated"] = isolate(make, examples_)
                c = fresh["counts"]
                print(name, group, [c[k] for k in ("defined", "wrong", "false", "safe_pair",
                       "rule", "wrong_rule", "complete", "both", "wrong_answer")], flush=True)
            if name in ("checked", "whole", "both"):
                print(name, "warm p95 ms", round(timed(make, {**cases["aa"], **cases["ab"]}), 2),
                      flush=True)
    if before != [state(m) for m in nets]:
        raise AssertionError("Model changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    flags.add_argument("--development", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if args.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text) if text else None)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Quantity attachment evidence changed")


if __name__ == "__main__":
    main()
