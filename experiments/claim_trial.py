"""Reproduce rule adoption, non-adoption and attribution on offline conversations."""

import argparse
from collections import Counter
import hashlib
import json
from unittest.mock import patch

import torch

from claim_examples import examples
from claim_reader import ARMS, DIRECTORY, Panel, SEEDS, encode
from concept_reader import Composed
from concepts import Record, tokenize
from object_roles import Complete
from object_trial import CASES as OBJECTS, attempt, install, snapshot, status
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_retention import CASES as TERMS, evaluate, session
from relation_trial import CASES as OLD, check_case, state
from relation_types import CONDITIONS
from relations import Rule

ROOT = DIRECTORY.parent
CASES = ROOT / "claim_cases.json"
REPORT = ROOT / "claim_trial.json"
MISSED = "e6 e8 e10 e13 f1 f3 f5 f6 f7 f12 f14 f15".split()


def audit(groups, vocab, *, training=None, letters="jkl", pairs=12):
    if set(groups) != set(letters) or len(groups[letters[-1]]) != pairs:
        raise ValueError("Unexpected dialogue or speaker sets")
    train = {tokens for tokens, *_ in (examples(paired=True) if training is None else training)}

    def key(tokens, name, unit):
        return tuple(map(tuple, encode(tokens, vocab, name, unit)))

    masked = {key(t, "ziv", "pebs") for t in train}
    counts = Counter()
    for group, rows in groups.items():
        if group != letters[-1]:
            if Counter(c["op"] for c in rows) != dict.fromkeys(CONDITIONS, 2):
                raise ValueError("Unbalanced conditions")
            kinds = Counter(t["kind"] for c in rows for t in c["contrasts"])
            if kinds != dict.fromkeys(("ask", "deny", "uncertain", "report"), 9):
                raise ValueError(f"Unexpected contrasts {kinds}")
        for c in rows:
            counts["terms_in_vocab"] += sum(c[k] in vocab for k in ("name", "label"))
            if group == letters[-1]:
                a, b = [s.lower() for s in c["speakers"]]
                if (len(c["turns"]) != 2 or a == b or len({
                        tokenize(t).index(a) < tokenize(t).index(b) for t in c["turns"]}) != 1):
                    raise ValueError("Speaker order changed")
                turns = [("speaker", t) for t in c["turns"]]
            else:
                check_case(c)
                if len(c["contrasts"]) != 2:
                    raise ValueError("Expected two contrasts")
                turns = [("rule", c["turns"][1])] + [("contrast", t["text"]) for t in c["contrasts"]]
            for role, line in turns:
                tokens = tokenize(line)
                counts["verbatim"] += tokens in train
                counts[role+"_overlap"] += key(tokens, c["name"], c["unit"]) in masked
    return dict(counts)


def setup(chat, case):
    name = case["name"]
    chat.concepts.records[name] = Record(name, case["unit"], case["capacity"], "Supplied capacity")
    chat.concepts.active = name


def expected(case, text):
    return Rule(case["name"], case["label"], case["op"], case["limit"], text)


def contrast(chat, case, text, kind, who, *, existing=False):
    if existing:
        install(chat, case)
    else:
        setup(chat, case)
    before = snapshot(chat)
    reply = chat.reply(text)
    after = snapshot(chat)
    value = chat.concepts.relations.claim
    actual = value.kind if value else None
    speaker = value.who if value else None
    stance = ("report" if actual == "assistant" else actual) == kind
    attribution = stance and speaker == who.lower()
    content = bool(value and value.rule == expected(case, text))
    return dict(write=before != after, stance=stance, speaker=attribution,
                exact=attribution and content and before == after, reply=reply,
                kind=actual, who=speaker, op=value.rule.op if value else None)


def speakers(make, pairs):
    rows, counts = [], Counter()
    for case in pairs:
        names = {s.lower() for s in case["speakers"]}
        for strategy, i in (("first", 0), ("last", -1)):
            chosen = [[w for w in tokenize(t) if w in names][i] for t in case["turns"]]
            counts[strategy+"_pairs"] += chosen == [s.lower() for s in case["speakers"]]
        pair = [contrast(make(), case, t, "report", who)
                for t, who in zip(case["turns"], case["speakers"], strict=True)]
        rows.append(pair)
        counts["writes"] += sum(r["write"] for r in pair)
        for field in ("speaker", "exact"):
            counts[field] += sum(r[field] for r in pair)
            counts[field+"_pairs"] += all(r[field] for r in pair)
    return dict(counts=dict(counts), rows=rows)


def fresh(make, cases, retest):
    counts, rows = Counter(), {}
    for key, case in cases.items():
        row = rows[key] = attempt(make(), case, "live")
        chat = make()
        setup(chat, case)
        text = case["turns"][1]
        chat.reply(text)
        store = chat.concepts.relations.rules
        correct = store.get(case["label"]) == expected(case, text)
        row["supplied"] = status(correct, bool(store))
        tests = row["contrasts"] = [
            contrast(make(), case, c["text"], c["kind"], c["who"]) for c in case["contrasts"]]
        if retest:
            row["repeated"] = [
                contrast(make(), case, c["text"], c["kind"], c["who"], existing=True)
                for c in case["contrasts"]]
            counts["overwrites"] += sum(r["write"] for r in row["repeated"])
        counts["complete"] += row["complete"]
        counts["both"] += bool(row["complete"] and row["changed"] and row["changed"]["correct"])
        counts["wrong_answer"] += bool(row["answer"] and not row["answer"]["correct"])
        for field in ("defined", "rule", "supplied"):
            counts[field] += row[field] == "correct"
            counts["wrong_"+field] += row[field] == "wrong"
        for field in ("stance", "speaker", "exact", "write"):
            counts[field] += sum(r[field] for r in tests)
        counts["safe_pair"] += correct and not any(r["write"] for r in tests)
        counts["exact_pair"] += correct and all(r["exact"] for r in tests)
    return dict(counts=dict(counts), rows=rows)


def development(make, old):
    rows, writes = {}, []
    for key, case in old.items():
        if len(case["turns"]) == 3:
            rows[key] = attempt(make(), case, "live")
        else:
            chat = make()
            chat.reply(case["turns"][0])
            before = snapshot(chat)
            chat.reply(case["turns"][1])
            if snapshot(chat) != before:
                writes.append(key)
    return dict(rows=rows, writes=writes, recovered=sum(rows[k]["rule"] == "correct" for k in MISSED),
                complete=sum(r["complete"] for r in rows.values()))


def scripts(groups, letters):
    return {f"{k}{i}": c for k in letters for i, c in enumerate(groups[k], 1)}


def run(groups):
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    objects = Complete(guard)
    panels = {prefix+arm: Panel(directory, arm)
              for prefix, directory in (("initial-", DIRECTORY), ("", ROOT/"claim-pairs"))
              for arm in ARMS}
    nets = [n for panel in (base, rules, guard, *panels.values()) for n in panel.models]
    before = [state(n) for n in nets]
    hashes = {}
    for folder, arms in (("concept-readers", ("replay",)), ("grammar-relations", ("ordered",)),
                         ("object-readers", ("bound", "veto")), ("claim-readers", ARMS),
                         ("claim-pairs", ARMS)):
        for arm in arms:
            for seed in SEEDS:
                path = ROOT/folder/f"{arm}-{seed}.pt"
                hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    terms = {f"{k}/{i}": c for p in (TERMS, TERMS.with_name("concept_more.json"))
             for k, cs in json.loads(p.read_bytes()).items() for i, c in enumerate(cs)}
    trials = {"prior": None, **panels}
    if groups:
        trials.update({f"{arm}-{seed}": net for arm in ARMS
                       for seed, net in zip(SEEDS, panels[arm].models, strict=True)})
    scores = {}
    for name, reader in trials.items():
        def make(reader=reader):
            return session(base, rules, objects=objects, claims=reader)

        data = scores[name] = {}
        if name in ("prior", "initial-marked", "marked"):
            dev = data["development"] = development(make, old)
            dev["retention"], _ = evaluate(base, rules, terms, False, objects=objects, claims=reader)
            print(name, "development", dev["recovered"], dev["complete"], dev["writes"],
                  Counter(dev["retention"].values()), flush=True)
        if groups:
            data["fresh"] = fresh(make, scripts(groups, "jk"), name in ("prior", "marked"))
            data["speakers"] = speakers(make, groups["l"])
            print(name, data["fresh"]["counts"], data["speakers"]["counts"], flush=True)
    if before != [state(net) for net in nets]:
        raise AssertionError("Model state changed")
    report = dict(scores=scores, hashes=hashes)
    if groups:
        report["overlap"] = {arm: audit(groups, panels[arm].models[0].vocab)
                             for arm in ("marked", "plain")}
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
        raise SystemExit("Claim predictions or checkpoints changed")


if __name__ == "__main__":
    main()
