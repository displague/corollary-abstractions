"""Do five-way capacity decisions improve offline chat with frozen address readers?"""

import argparse
from collections import Counter
from dataclasses import replace
import hashlib
import json
from unittest.mock import patch

import torch

from claim_reader import Panel
from claim_trial import (OBJECTS, OLD, ROOT, TERMS, development, expected, scripts,
                         setup, speakers, state)
from claim_context_trial import CASES as HISTORY
from concept_reader import Composed
from concepts import tokenize
from intro_reader import Introductions, load as load_intro
from intro_trial import CASES as EARLIER, REPORT as BASELINE, Trace, study, timed
from limit_reader import ARMS, DIRECTORY, KINDS, SEEDS, Combine, encode, load
from object_roles import Complete, read_turn
from object_trial import install, snapshot
from object_veto import Guarded
from relation_reader import Panel as Rules
from relation_retention import evaluate, session
from relation_trial import check_case, result
from relation_types import CONDITIONS, NUMERALS
from relations import Inventory, Rule
from train_limits import examples

CASES = ROOT/"limit_cases.json"
REPORT = ROOT/"limit_trial.json"


def statements(c):
    yield "capacity", c["turns"][0]
    for item in c["contrasts"]:
        yield item["kind"], item["text"]


def audit(groups, vocab):
    train = examples()
    masked = {tuple(encode(t, vocab)[0]) for t in train}
    counts = Counter()
    if set(groups) != set("xy"):
        raise ValueError("Unexpected groups")
    for key, rows in groups.items():
        if Counter(c["op"] for c in rows) != dict.fromkeys(CONDITIONS, 2):
            raise ValueError("Unbalanced conditions")
        for c in rows:
            check_case(c)
            if (len(c["turns"]) != 3 or Counter(k for k, _ in statements(c)) !=
                    dict.fromkeys(KINDS, 1) or len(set(c["values"])) != len(c["values"])
                    or 0 not in c["values"] or c["limit"] not in [None, *c["values"]]):
                raise ValueError(f"Check contrasts and values for {c['name']}")
            counts["known"] += c["name"] in vocab
            for kind, line in statements(c):
                t = tokenize(line)
                n = [(i, int(w) if w.isdecimal() else NUMERALS[w])
                     for i, w in enumerate(t) if w.isdecimal() or w in NUMERALS]
                if (len(n) != 1 or n[0][1] != c["capacity"] or c["name"] not in t
                        or c["unit"] not in t):
                    raise ValueError(f"Unmatched capacity {c['name']} {kind}")
                counts["unreadable"] += read_turn(line) is None
                counts["verbatim"] += t in train
                counts["masked_"+kind] += tuple(encode(t, vocab)[0]) in masked
                if kind == "capacity":
                    counts[key+"_number_first"] += n[0][0] < t.index(c["name"])
    return dict(counts)


def score_kinds(models, cases):
    """Count a five-way tie as missed. The routing vote is separately binary."""
    totals, guesses = Counter(), {}
    for key, c in cases.items():
        guesses[key] = {}
        for kind, line in statements(c):
            t = read_turn(line)
            votes = [m.predict(t) for m in models] if t else []
            guess = next((k for k in KINDS if votes.count(k)*2 > len(models)), None)
            totals[kind] += guess == kind
            totals["no_majority"] += guess is None
            guesses[key][kind] = guess
    return dict(counts=dict(totals), guesses=guesses)


def isolate(make, cases):
    """Test each downstream step with the preceding facts supplied exactly."""
    counts, rows = Counter(), {}
    for key, c in cases.items():
        chat, _ = make()
        setup(chat, c)
        line = c["turns"][1]
        chat.reply(line)
        rules = chat.concepts.relations.rules
        rule = rules == {c["label"]: expected(c, line)}
        chat, _ = make()
        install(chat, c)
        out = result(chat, c, c["turns"][2], c["values"])
        counts["rule"] += rule
        counts["wrong_rule"] += bool(rules) and not rule
        counts["answer"] += bool(out and out["correct"])
        counts["wrong_answer"] += bool(out and not out["correct"])
        rows[key] = dict(rule=rule, answer=out)
    return dict(counts=dict(counts), rows=rows)


def interference(make, cases, trial):
    counts = Counter()
    for key, c in cases.items():
        row = trial["rows"][key]
        for item, alt in zip(c["contrasts"], row["contrasts"], strict=True):
            counts[item["kind"]] += alt["write"]
            # The same turn must also leave an unrelated existing record intact.
            chat, _ = make()
            if {"glippet", "glippets", "florp", "florps"}.intersection(tokenize(item["text"])):
                raise ValueError("Probe name collides with background record")
            setup(chat, dict(name="glippet", unit="pins", capacity=8))
            store = chat.concepts
            store.records["glippet"] = replace(store.records["glippet"], count=3, fill=2,
                                               count_source="Supplied", fill_source="Supplied")
            store.relations.rules["florp"] = Rule("glippet", "florp", "full", None, "Supplied")
            store.relations.inventory["glippet"] = Inventory((2, 2, 2), "Supplied")
            before = snapshot(chat)
            chat.reply(item["text"])
            alt["active_write"] = before != snapshot(chat)
            counts["active_"+item["kind"]] += alt["active_write"]
    return dict(counts)


def run(groups):
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    claims = Panel(ROOT/"claim-pairs")
    guard = Guarded(ROOT/"object-readers")
    checked = Complete(guard)
    replay = Introductions(checked, [load_intro(ROOT/"intro-replay", "ordered", s)
                                     for s in SEEDS], unanimous=False)
    panels = {arm: [load(DIRECTORY, arm, s) for s in SEEDS] for arm in ARMS}
    candidates = {"checked": checked, "replay": replay, "combined": Combine(replay, ()),
                  **{arm: Combine(replay, models) for arm, models in panels.items()}}
    if groups:
        candidates.update({f"{k}-{s}": Combine(replay, [m]) for k, models in panels.items()
                           for s, m in zip(SEEDS, models, strict=True)})
    nets = [n for p in (base, rules, guard, claims, replay) for n in p.models]
    nets.extend(n for models in panels.values() for n in models)
    before = [state(n) for n in nets]
    reference = json.loads(BASELINE.read_bytes())
    hashes = {k: v for k, v in reference["hashes"].items()
              if not k.startswith(("intro-readers/", "intro-replay/pooled"))}
    for name, h in hashes.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != h:
            raise ValueError(f"Changed dependency {name}")
    for arm in ARMS:
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    dev = scripts(json.loads(EARLIER.read_bytes()), "vw")
    swaps = json.loads(HISTORY.read_bytes())["p"]
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    terms = {f"{k}/{i}": c for path in (TERMS, TERMS.with_name("concept_more.json"))
             for k, cs in json.loads(path.read_bytes()).items() for i, c in enumerate(cs)}
    scores = {}
    report = dict(scores=scores, hashes=hashes)
    if groups:
        cases = scripts(groups, "xy")
        report["audit"] = audit(groups, panels["ordered"][0].vocab)
        print(report["audit"], flush=True)
    for name, model in candidates.items():
        def make(model=model):
            trace = Trace(model)
            trace.requires_approval = getattr(model, "requires_approval", False)
            return session(base, rules, objects=trace, claims=claims), trace

        data = scores[name] = {}
        if name in ("checked", "replay", "combined", *ARMS):
            vw = data["development"] = study(make, dev)
            rec = data["old"] = development(lambda: make()[0], old)
            retention, _ = evaluate(base, rules, terms, False, objects=model, claims=claims,
                                    mark_missing=True)
            rec["retention"] = retention
            pairs = data["speakers"] = speakers(lambda: make()[0], swaps)
            print(name, "development", vw["counts"], flush=True)
            print(name, rec["complete"], rec["recovered"], rec["writes"],
                  Counter(retention.values()), pairs["counts"], flush=True)
        if groups:
            fresh = data["fresh"] = study(make, cases)
            if isinstance(model, Combine) and model.models:
                data["intent"] = score_kinds(model.models, cases)
            if name in ("checked", "replay", "combined", *ARMS):
                data["writes"] = interference(make, cases, fresh)
                print(name, "warm p95 ms", round(timed(make, cases), 2), data["writes"], flush=True)
            if name == "ordered":
                data["supplied"] = isolate(make, cases)
            print(name, "fresh", fresh["counts"], flush=True)
    if before != [state(n) for n in nets]:
        raise AssertionError("Model state changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--write", action="store_true")
    actions.add_argument("--check", action="store_true")
    actions.add_argument("--development", action="store_true")
    opts = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if opts.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text) if text else None)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if opts.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if opts.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Capacity scope evidence changed")


if __name__ == "__main__":
    main()
