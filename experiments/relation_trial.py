"""Offline test of rule direction, applicability, context and object-level results."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from unittest.mock import patch

import torch

from concept_reader import Composed
from concepts import Record, tokenize
from relation_examples import examples
from relation_reader import ARMS, DIRECTORY, Panel, SEEDS, encode
from relation_retention import session
from relation_types import COMPARISONS, CONDITIONS, read
from relations import extract

CASES = DIRECTORY.parent / "relation_cases.json"
REPORT = DIRECTORY.parent / "relation_trial.json"


def expected(case, values):
    """Independent reference, using ranges rather than the executor."""
    top, limit = case["capacity"], case["limit"]
    op = case["op"]
    if op in COMPARISONS:
        good = {"eq": {limit}, "lt": range(limit), "le": range(limit+1),
                "gt": range(limit+1, top+1), "ge": range(limit, top+1)}[op]
    else:
        good = {"full": {top}, "empty": {0}, "not_full": range(top),
                "partial": range(1, top)}[op]
    return tuple(i for i, n in enumerate(values, 1) if n in good)


def check_case(case):
    if len(case["turns"]) == 2:
        return
    if (len(case["turns"]) != 3 or case["op"] not in CONDITIONS
            or (case["op"] in COMPARISONS) != (type(case["limit"]) is int)
            or not 3 <= len(case["values"]) <= 4
            or not all(0 <= n <= case["capacity"] for n in case["values"])
            or not 0 < len(expected(case, case["values"])) < len(case["values"])):
        raise ValueError(f"Invalid fixture for {case['name']}")


def direction(pair, text):
    words = tokenize(text)
    return words.index(pair["name"]) < words.index(pair["label"])


def audit(groups, vocab):
    if set(groups) != set("abc") or len(groups["c"]) != 20:
        raise ValueError("Expected two dialogue sets and twenty reversals")
    train = {t for t, *_ in examples()}

    def key(t):
        return tuple(map(tuple, encode(t, vocab)))

    encoded = {key(t) for t in train}
    counts = Counter()
    for group in "ab":
        if Counter(len(c["turns"]) for c in groups[group]) != {3: 16, 2: 16}:
            raise ValueError("Unexpected script counts")
        for c in groups[group]:
            check_case(c)
            for i, t in enumerate(c["turns"]):
                counts["verbatim"] += tokenize(t) in train
                if key(tokenize(t)) in encoded:
                    counts[f"encoded_{len(c['turns'])}_{i}"] += 1
    for p in groups["c"]:
        a, b = p["forward"], p["reverse"]
        if Counter(tokenize(a)) != Counter(tokenize(b)):
            raise ValueError("Word bags differ")
        counts["same_order"] += direction(p, a) == direction(p, b)
        counts["encoded_pairs_either"] += any(key(tokenize(t)) in encoded for t in (a, b))
        counts["verbatim"] += sum(tokenize(t) in train for t in (a, b))
    counts["terms_in_vocab"] = sum(c[k] in vocab for g in groups.values() for c in g
                                    for k in ("name", "label") if k in c)
    return dict(counts)


def paired(pairs, reader=None, first=True):
    counts = Counter()
    predictions = []
    for case in pairs:
        correct, exact, output = True, True, []
        fixed = direction(case, case["forward"]) == direction(case, case["reverse"])
        for way in ("forward", "reverse"):
            text = case[way]
            name, label = case["name"], case["label"]
            if way == "reverse":
                name, label = label, name
            if reader is None:
                right = direction(case, text) == (first == (way == "forward"))
            else:
                sentence = read(text)
                p = reader.classify(sentence) if sentence else None
                output.append(asdict(p) if p else None)
                right = bool(p and p.action in CONDITIONS and p.source >= 0 and p.target >= 0
                             and (sentence.tokens[p.source], sentence.tokens[p.target]) == (name, label))
                actual = extract(p, sentence, text) if right else None
                exact &= bool(actual and (actual.op, actual.limit) == (case["op"], case["limit"]))
            counts["directions"] += right
            correct &= right
        counts["pairs"] += correct
        counts["same_order_pairs"] += correct and fixed
        if reader is not None:
            counts["exact"] += exact
            counts["same_order_exact"] += exact and fixed
            predictions.append(output)
    return dict(counts=dict(counts), predictions=predictions)


def result(chat, case, text, values):
    reply = chat.reply(text)
    decisions = chat.concepts.relations.last
    if not decisions:
        return None
    verdict, = decisions
    reference = expected(case, values)
    correct = (verdict.values == tuple(values) and verdict.matches == reference
               and verdict.rule.label == case["label"]
               and reply.startswith(f"{len(reference)} of {len(values)} {case['name']}s qualify"))
    return dict(correct=correct, positions=verdict.matches, values=verdict.values, reply=reply)


def score(cases, base, reader, *, supplied):
    counts = Counter()
    predictions = []
    for case in cases:
        name = case["name"]
        text, rule_text = case["turns"][:2]
        chat = session(base, reader)
        store = chat.concepts
        if supplied:
            store.records[name] = Record(name, case["unit"], case["capacity"], text)
            store.active = name
        else:
            chat.reply(text)
        rec = store.records.get(name)
        grounded = bool(rec and (rec.unit, rec.capacity) == (case["unit"], case["capacity"]))
        before = dict(store.records)
        reply = chat.reply(rule_text)
        rules = store.relations.rules
        item = dict(grounded=grounded, rules=[asdict(r) for r in rules.values()], reply=reply)
        predictions.append(item)
        if len(case["turns"]) == 2:
            counts["negative_setup"] += grounded
            counts["false"] += bool(rules)
            counts["other_mutation"] += before != store.records
            continue
        counts["defined"] += grounded
        target = rules.get(case["label"])
        linked = bool(target and (target.name, target.op, target.limit)
                      == (name, case["op"], case["limit"]))
        counts["rule"] += linked
        counts["wrong_rule"] += bool(rules) and not linked
        values = case["values"]
        answer = result(chat, case, case["turns"][2], values)
        item["application"] = answer
        success = bool(grounded and linked and answer and answer["correct"])
        counts["complete"] += success
        counts["wrong_application"] += bool(answer and not answer["correct"])
        # Change only the supplied inventory, reusing the same rule and session.
        yes = expected(case, values)
        positive = values[yes[0]-1]
        negative = next(v for i, v in enumerate(values, 1) if i not in yes)
        changed = [negative if i in yes else positive for i in range(1, len(values)+1)]
        follow = f"My {name}s hold " + ", ".join(map(str, changed)) + f" {case['unit']}."
        other = result(chat, case, follow, changed)
        item["changed"] = other
        counts["both"] += bool(success and other and other["correct"])
    return dict(counts=dict(counts), predictions=predictions)


def state(net):
    h = hashlib.sha256()
    for tensor in net.state_dict().values():
        h.update(tensor.numpy().tobytes())
    return h.hexdigest()


def run(groups):
    report = {"hashes": {}, "scores": {}}
    base = Composed(DIRECTORY.parent / "concept-readers", "replay")
    pairs = groups["c"]
    cases = groups["a"] + groups["b"]
    for seed in SEEDS:
        path = DIRECTORY.parent / "concept-readers" / f"replay-{seed}.pt"
        report["hashes"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    report["first"] = paired(pairs)["counts"]
    report["last"] = paired(pairs, first=False)["counts"]
    before = [state(m) for m in base.models]
    for arm in ARMS:
        panel = Panel(DIRECTORY, arm)
        if arm == "ordered":
            report["overlap"] = audit(groups, panel.models[0].vocab)
        states = [state(m) for m in panel.models]
        variants = {arm: panel}
        for seed, net in zip(SEEDS, panel.models, strict=True):
            key = f"{arm}-{seed}"
            path = DIRECTORY / (key+".pt")
            report["hashes"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            variants[key] = net
        for name, model in variants.items():
            report["scores"][name] = dict(
                roles=paired(pairs, model),
                live=score(cases, base, model, supplied=False),
                supplied=score(cases, base, model, supplied=True))
        if states != [state(m) for m in panel.models]:
            raise AssertionError("Rule reader changed during inference")
    if before != [state(m) for m in base.models]:
        raise AssertionError("Concept reader changed during inference")
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    flags = ap.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = ap.parse_args()
    torch.set_num_threads(1)
    text = CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text))
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    print(report["overlap"], report["first"], report["last"])
    for name, variants in report["scores"].items():
        print(name, *(v["counts"] for v in variants.values()))
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Relation predictions or weights changed")


if __name__ == "__main__":
    main()
