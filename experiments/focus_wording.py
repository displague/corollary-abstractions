"""Paired paraphrases of a capacity inside the same two propositions."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from unittest.mock import patch

import torch

from claim_reader import Panel
from claim_trial import ROOT, TERMS, state
from concept_reader import Composed
from concepts import Record, tokenize
from focus_reader import SEEDS, Focused, encode, locate, reader, selected
from focus_trial import CASES as PREVIOUS, REPORT as PRIOR, Control, XY, attachment, dependencies
from object_roles import read_turn
from object_trial import snapshot
from relation_reader import Panel as Rules
from relation_retention import session
from train_focus import examples

CASES = ROOT/"focus_wording_cases.json"
REPORT = ROOT/"focus_wording.json"


def generic_subjects(cases):
    """Post-study counterfactual, edited manually by case. Never part of inference."""
    owners = ("Anna's", "West Bakery's", "Ingrid's", "Hill Farm's", "Marco's", "Sonia's",
              "Robin's", "Lucy's", "River Lodge's", "Hugo's", "Delta Freight's", "Jade's",
              "Ola's", "Camp Birch's", "Tara's", "Green Market's", "Nell's", "Pablo's")
    edited = []
    for owner, c in zip(owners, cases, strict=True):
        row = c.copy()
        for key in ("plain", "alternative"):
            if not c[key].startswith(owner+" "+c["name"]+" "):
                raise ValueError("Unexpected AC subject")
            row[key] = "a" + c[key][len(owner):]
        edited.append(row)
    return edited


def assemble(case, style):
    """Render the author's pair without feeding annotations to any reader."""
    capacity = case[style]
    aside, frame, join = (case[k] for k in ("aside", "frame", "join"))

    def line(a, b):
        return join.join((a, b) if case["first"] else (b, a)) + "."

    return dict(name=case["name"], capacity=case["capacity"], unit=case["unit"], kind=case["kind"],
                teach=line(capacity, frame+aside), contrast=line(frame+capacity, aside))


def audit(cases, vocab):
    train = examples()
    masked = {tuple(encode(t, vocab)[0]) for t in train}
    if (len({c["name"] for c in cases}) != 18 or
            Counter(c["kind"] for c in cases) != dict.fromkeys(("report", "deny", "hypothetical"), 6)):
        raise ValueError("Unexpected pair balance")
    counts = Counter()
    for c in cases:
        if tokenize(c["plain"]) == tokenize(c["alternative"]) or type(c["first"]) is not bool:
            raise ValueError("Expected two distinct wordings and an order")
        counts["first"] += c["first"]
        counts["two_sentences"] += c["join"] == ". "
        counts["known"] += c["name"] in vocab
        for style in ("plain", "alternative"):
            row = assemble(c, style)
            a, b = [tokenize(row[k]) for k in ("teach", "contrast")]
            if a == b or Counter(a) != Counter(b):
                raise ValueError("Unmatched token multisets")
            for field in ("teach", "contrast"):
                t = read_turn(row[field])
                if (not t or [n for _, n in t.quantities] != [c["capacity"]]
                        or any(t.tokens.count(c[k]) != 1 for k in ("name", "unit"))):
                    raise ValueError(f"Missing matched arguments for {c['name']}")
                counts["verbatim"] += t.tokens in train
                counts["masked"] += tuple(encode(t.tokens, vocab)[0]) in masked
    return dict(counts)


def measure(make, cases):
    counts, rows = Counter(), []
    for c in cases:
        direct, other = make(), make()
        reply = direct.reply(c["teach"])
        target = Record(c["name"], c["unit"], c["capacity"], c["teach"])
        actual = snapshot(direct)
        taught = actual == ({c["name"]: target}, {}, {})
        wrong = any(actual) and not taught
        before = snapshot(other)
        contrast = other.reply(c["contrast"])
        write = snapshot(other) != before
        rows.append(dict(name=c["name"], teach=taught, wrong=wrong, write=write,
                         reply=reply, contrast=contrast))
        counts["teach"] += taught
        counts["wrong"] += wrong
        counts["writes"] += write
        counts["safe_pair"] += taught and not write
    return dict(counts=dict(counts), rows=rows)


def trace(model, line):
    t = read_turn(line)
    focus = locate(t, model.models)
    part = selected(t, focus.start, focus.stop)
    votes = [m.predict(part) for m in model.downstream.models]
    return dict(focus=asdict(focus), votes=votes, allowed=2*votes.count("capacity") > len(votes))


def stages(model, rows, results):
    counts, traces = Counter(), []
    for c, r in zip(rows, results, strict=True):
        a, b = (trace(model, c[k]) for k in ("teach", "contrast"))
        permitted = a["focus"]["kind"] == "capacity"
        if ((r["teach"] or r["wrong"]) and not (permitted and a["allowed"])) or (
                r["write"] and not (b["focus"]["kind"] == "capacity" and b["allowed"])):
            raise AssertionError("Write without permission")
        step = ("focus" if not permitted else "earlier" if not a["allowed"] else
                "learned" if r["teach"] else "addresses")
        counts[step] += 1
        traces.append(dict(name=c["name"], stage=step, positive=a, negative=b))
    return dict(rows=traces, counts=dict(counts))


def previous(model, history):
    result = {}
    for letter, cases in json.loads(PREVIOUS.read_bytes()).items():
        rows = []
        results = []
        for i, c in enumerate(cases, 1):
            rows.append(dict(c, teach=c["turns"][0]))
            row = history[letter]["rows"][letter+str(i)]
            results.append(dict(teach=row["defined"] == "correct", wrong=row["defined"] == "wrong",
                                write=row["contrasts"][0]["write"]))
        result[letter] = stages(model, rows, results)
    older = result["older"] = {}
    for path in (TERMS, TERMS.with_name("concept_more.json"), XY):
        for group, cases in json.loads(path.read_bytes()).items():
            for i, c in enumerate(cases):
                if (group, i) in (("a", 11), ("b", 2), ("c", 0), ("c", 4), ("x", 16)):
                    older[f"{group}/{i}"] = trace(model, c["turns"][0])
    return result


def run(cases):
    history = json.loads(PRIOR.read_bytes())
    digest = hashlib.sha256(PREVIOUS.read_text(encoding="utf-8").encode()).hexdigest()
    if digest != history["cases_sha256_lf"]:
        raise ValueError("AA/AB fixture changed")
    hashes = dependencies()
    if hashes != history["hashes"]:
        raise ValueError("Only the frozen AA/AB models are eligible")
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    claims = Panel(ROOT/"claim-pairs")
    both = reader(ROOT)
    gate = both.downstream
    checked = gate.replay.inventory
    panels = (base, rules, claims, checked.reader, gate.replay, gate, both)
    nets = [m for p in panels for m in p.models]
    before = [state(m) for m in nets]
    report = dict(hashes=hashes, audit=audit(cases, both.models[0].vocab),
                  previous=previous(both, history["scores"]["both"]), scores={})
    print(report["audit"])
    candidates = {"checked": checked, "whole": gate, "sentence": Control(gate),
                  "span": Focused(gate, both.models, check=False), "both": both}
    candidates.update({f"both-{seed}": Focused(gate, [m])
                       for seed, m in zip(SEEDS, both.models, strict=True)})
    for name, model in candidates.items():
        data = report["scores"][name] = {}

        def make(model=model):
            return session(base, rules, objects=model, claims=claims)

        wins = {}
        for style in ("plain", "alternative"):
            rows = [assemble(c, style) for c in cases]
            side = data[style] = measure(make, rows)
            if name.startswith("both"):
                side["scope"] = attachment(model.models, {r["name"]: r for r in rows})
                side["stages"] = stages(model, rows, side["rows"])
            wins[style] = {r["name"] for r in side["rows"] if r["teach"] and not r["write"]}
        a, b = wins["plain"], wins["alternative"]
        data["paired"] = dict(plain_only=sorted(a-b), alternative_only=sorted(b-a), both=sorted(a & b))
        print(name, data["plain"]["counts"], data["alternative"]["counts"], len(a-b), len(b-a))
    if before != [state(m) for m in nets]:
        raise AssertionError("Model changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    parser.add_argument("--generic", action="store_true", help="Counterfactual with generic subjects")
    args = parser.parse_args()
    output = REPORT.with_name("focus_generic.json") if args.generic else REPORT
    torch.set_num_threads(1)
    text = CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        cases = json.loads(text)
        if args.generic:
            cases = generic_subjects(cases)
        report = run(cases)
        if args.generic:
            report["generic"] = cases
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with output.open("xb") as f:
            f.write(encoded.encode())
    if args.check and output.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Paraphrase evidence changed")


if __name__ == "__main__":
    main()
