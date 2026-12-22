"""Paired offline conversations for definition and quantity assignment."""

import argparse
from collections import Counter
import hashlib
import json
from unittest.mock import patch

import torch

from concept_reader import Composed
from concepts import Record, tokenize
from object_reader import DIRECTORY, SEEDS, Panel, encode
from object_roles import POSITIONS, Reading, read_turn
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_retention import CASES as TERMS, evaluate, session
from relation_trial import CASES as OLD, check_case, expected, result, state
from relations import Inventory, Rule
from train_objects import examples

CASES = DIRECTORY.parent / "object_cases.json"
REPORT = DIRECTORY.parent / "object_trial.json"
PROBES = (
    "A vek holds about 6 pins.", "A vek could hold 6 pins.",
    "A vek may hold 6 pins.", "A vek might hold 6 pins.",
    "Each vek would fit roughly six pins.", "A vek has room for almost six pins.",
    "Someone told me a vek holds six pins.", "Imagine a vek fits six pins.",
)


def probes(base, rules, model):
    writes = []
    for line in PROBES:
        chat = session(base, rules, objects=model)
        chat.reply(line)
        writes.append(bool(chat.concepts.records))
    return writes


class MentionOrder:
    """Same network, same selected numbers. Suppress only which object each refers to."""
    def __init__(self, model):
        self.model = model

    def classify(self, turn):
        p = self.model.classify(turn)
        if not p or p.action != "indexed":
            return p
        ranks = sorted(t for t in p.roles if t in POSITIONS)
        if ranks != list(POSITIONS[:len(ranks)]):
            return p
        order = iter(ranks)
        return Reading(p.action, tuple(next(order) if t in POSITIONS else t for t in p.roles))


def install(chat, case):
    name, unit, label = case["name"], case["unit"], case["label"]
    text, rule_text = case["turns"][:2]
    store = chat.concepts
    store.records[name] = Record(name, unit, case["capacity"], text)
    store.relations.rules[label] = Rule(name, label, case["op"], case["limit"], rule_text)
    store.active = name


def status(correct, attempted):
    return "correct" if correct else "wrong" if attempted else "miss"


def attempt(chat, case, mode):
    name, label = case["name"], case["label"]
    teach, rule, report = case["turns"]
    store = chat.concepts
    binding = store.objects
    if mode == "reports":
        store.objects = None
    chat.reply(teach)
    rec = store.records.get(name)
    defined = rec and (rec.capacity, rec.unit) == (case["capacity"], case["unit"])
    row = dict(defined=status(defined, bool(store.records)))
    chat.reply(rule)
    target = store.relations.rules.get(label)
    linked = target and (target.name, target.op, target.limit) == (name, case["op"], case["limit"])
    row["rule"] = status(linked, bool(store.relations.rules))
    store.objects = None if mode == "definitions" else binding
    values = case["values"]
    answer = result(chat, case, report, values)
    row["answer"] = answer
    row["complete"] = bool(defined and linked and answer and answer["correct"])
    matches = expected(case, values)
    yes = values[matches[0]-1]
    no = next(v for i, v in enumerate(values, 1) if i not in matches)
    other = [no if i in matches else yes for i in range(1, len(values)+1)]
    follow = f"My {name}s hold " + ", ".join(map(str, other)) + f" {case['unit']}."
    row["changed"] = result(chat, case, follow, other)
    return row


def positive(base, rules, model, cases, mode="live"):
    rows, counts = {}, Counter()
    for key, case in cases.items():
        row = attempt(session(base, rules, objects=model), case, mode)
        rows[key] = row
        counts["defined"] += row["defined"] == "correct"
        counts["wrong_definition"] += row["defined"] == "wrong"
        counts["rule"] += row["rule"] == "correct"
        counts["wrong_rule"] += row["rule"] == "wrong"
        counts["wrong_answer"] += bool(row["answer"] and not row["answer"]["correct"])
        counts["complete"] += row["complete"]
        counts["both"] += bool(row["complete"] and row["changed"] and row["changed"]["correct"])
        if mode == "live":
            chat = session(base, rules, objects=model)
            install(chat, case)
            out = result(chat, case, case["turns"][2], case["values"])
            row["supplied"] = out
            counts["supplied"] += bool(out and out["correct"])
            counts["wrong_supplied"] += bool(out and not out["correct"])
    return dict(counts=dict(counts), rows=rows)


def snapshot(chat):
    store = chat.concepts
    return dict(store.records), dict(store.relations.rules), dict(store.relations.inventory)


def challenges(base, rules, model, negative, interruptions):
    counts = Counter()
    mutations = {}
    for key, c in negative.items():
        chat = session(base, rules, objects=model)
        chat.reply(c["turns"][0])
        rec = chat.concepts.records.get(c["name"])
        counts["grounded"] += bool(rec and (rec.unit, rec.capacity) == (c["unit"], c["capacity"]))
        before = snapshot(chat)
        reply = chat.reply(c["turns"][1])
        changed = before != snapshot(chat)
        counts["negative"] += changed
        if changed:
            mutations[key] = reply
        # Hold setup constant even if the first turn was missed.
        chat = session(base, rules, objects=model)
        chat.concepts.records[c["name"]] = Record(c["name"], c["unit"], c["capacity"], c["turns"][0])
        chat.concepts.active = c["name"]
        before = snapshot(chat)
        reply = chat.reply(c["turns"][1])
        changed = before != snapshot(chat)
        counts["negative_supplied"] += changed
        if changed:
            mutations[key+"/supplied"] = reply
    for i, c in enumerate(interruptions):
        chat = session(base, rules, objects=model)
        name, unit = c["name"], c["unit"]
        install(chat, dict(**c, op="full", limit=None, capacity=10,
                           turns=[f"A {name} holds 10 {unit}.", f"A full {name} is a {c['label']}."]))
        store = chat.concepts
        store.relations.record(store.records, store.records[name], store.relations.for_name(name),
                               (10, 3, 7), f"My {name}s contain 10, 3 and 7 {unit}.")
        before = snapshot(chat)
        reply = chat.reply(c["turn"])
        changed = before != snapshot(chat)
        counts["interruption"] += changed
        if changed:
            mutations[f"g{i+1}"] = reply
    return dict(counts=dict(counts), mutations=mutations)


def audit(groups, models):
    if set(groups) != set("efg") or len(groups["g"]) != 24:
        raise ValueError("Invalid blind collections")
    vocab = models["bound"].models[0].vocab
    rows = examples("scope")
    raw = {t for t, *_ in rows}

    def key(t, item=None, unit=None):
        return tuple(map(tuple, encode(t, vocab, item=item, unit=unit)))

    encoded = {key(t, "zivs", "pebs") if "zivs" in t else key(t) for t in raw}
    counts = Counter()
    for group in "ef":
        if [len(c["turns"]) for c in groups[group]] != [3]*16 + [2]*16:
            raise ValueError("Unexpected script lengths")
        for i, c in enumerate(groups[group]):
            check_case(c)
            counts["terms_in_vocab"] += sum(c[k] in vocab for k in ("name", "label") if k in c)
            for j, t in enumerate(c["turns"]):
                tokens = tokenize(t)
                counts["verbatim"] += tokens in raw
                if j == 0:
                    counts["definition_match"] += key(tokens) in encoded
                elif j == 2:
                    counts["report_match"] += key(tokens, c["name"]+"s", c["unit"]) in encoded
                    turn = read_turn(t)
                    if not turn:
                        counts["unreadable"] += 1
                    elif i >= 8:
                        # Generous control. Even a perfect selector must take a subsequence.
                        numbers = iter(v for _, v in turn.quantities)
                        counts["shuffled_subsequence_possible"] += all(v in numbers for v in c["values"])
    return dict(counts)


def run(groups):
    dev = json.loads(OLD.read_bytes())
    root = DIRECTORY.parent
    base = Composed(root/"concept-readers", "replay")
    rules = Rules(root/"grammar-relations", "ordered")
    models = {arm: Panel(DIRECTORY, arm) for arm in ("joint", "bound", "scope")}
    guarded = Guarded(DIRECTORY)
    overlap = audit(groups, models) if groups else None
    nets = [n for model in [base, rules, *models.values(), guarded] for n in model.models]
    before = [state(net) for net in nets]
    hashes = {}
    for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"),
                        ("object-readers", "joint"), ("object-readers", "bound"),
                        ("object-readers", "scope"), ("object-readers", "veto")):
        for seed in SEEDS:
            path = root/folder/f"{arm}-{seed}.pt"
            hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    scores = {}
    trials = {"prior": None, **models, "guarded": guarded}
    old = {f"{k}/{i}": c for path in (TERMS, TERMS.with_name("concept_more.json"))
           for k, group in json.loads(path.read_bytes()).items() for i, c in enumerate(group)}
    if groups:
        trials.update({f"{arm}-{seed}": m for arm, panel in models.items()
                       for seed, m in zip(SEEDS, panel.models, strict=True)})
        trials["mention"] = MentionOrder(guarded)
    for name, model in trials.items():
        data = scores[name] = {}
        if name in ("prior", "bound", "joint", "scope", "guarded"):
            retention, ms = evaluate(base, rules, old, False, objects=model)
            data["retention"] = retention
            data["uncertain"] = probes(base, rules, model)
            print(name, "old", Counter(retention.values()), round(ms, 2), "ms p95",
                  sum(data["uncertain"]), "scope errors", flush=True)
        for group, source in (("development", dev), ("fresh", groups)):
            if not source or (group == "development" and "retention" not in data):
                continue
            scripts = {f"{k}{i+1}": c for k in ("ab" if source is dev else "ef")
                       for i, c in enumerate(source[k])}
            cases = {k: c for k, c in scripts.items() if len(c["turns"]) == 3}
            neg = {k: c for k, c in scripts.items() if len(c["turns"]) == 2}
            table = positive(base, rules, model, cases)
            data[group] = table
            risk = challenges(base, rules, model, neg, source.get("g", []))
            table["challenges"] = risk
            print(name, group, table["counts"], risk["counts"], flush=True)
            if name == "guarded":
                for mode in ("definitions", "reports"):
                    table[mode] = positive(base, rules, model, cases, mode)["counts"]
                    print(mode, table[mode], flush=True)
    if before != [state(net) for net in nets]:
        raise AssertionError("Model state changed")
    report = dict(scores=scores, hashes=hashes)
    if groups:
        report["overlap"] = overlap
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
        report = run(json.loads(text) if text else None)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Object predictions or checkpoints changed")


if __name__ == "__main__":
    main()
