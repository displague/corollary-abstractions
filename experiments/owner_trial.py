"""Supplied versus learned role addresses in the same offline chat path."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_reader import Panel as Claims
from claim_trial import OBJECTS, OLD, ROOT, development, scripts, speakers, state
from claim_context_trial import CASES as PRIOR
from concept_reader import Composed
from concepts import Proposal, Store
from dialogue import Chat
from focus_trial import REPORT as DEPENDENCIES
from object_roles import Complete
from object_trial import snapshot
from object_veto import Guarded
from owned import Claim, Reading, request
from owner_reader import ARMS, DIRECTORY, SEEDS, Panel, encode, load
from reader_registry import Registry
from relation_reader import Panel as Rules
from train_owners import examples, replay

CASES = ROOT/"owner_cases.json"
REPORT = ROOT/"owner_trial.json"


def events(c):
    name, unit = c["name"], c["unit"]
    if "owners" in c:
        a, b = [s.casefold() for s in c["owners"]]
        third = c["speaker"].casefold()
        x, y, z = c["limits"]
        if len({a, b, third}) != 3 or len({x, y, z}) != 3:
            raise ValueError("Need three people and different amounts")
        rows = [("assert", a, None, x), ("assert", b, None, y), ("ask", None, None, None),
                ("assert", a, third, y), ("deny", a, third, y), ("uncertain", a, third, y),
                ("deny", b, None, x), ("uncertain", b, None, x), ("correct", a, None, z),
                ("ask", b, None, None), ("ask", a, None, None), ("ask", None, None, None)]
    else:
        a, b = [s.casefold() for s in c["people"]]
        if a == b:
            raise ValueError("Expected two people")
        rows = [(c["kind"], b, a, c["capacity"]), (c["kind"], a, b, c["capacity"])]
    return [Claim(act, name, unit, n, owner, speaker, text)
            for (act, owner, speaker, n), text in zip(rows, c["turns"], strict=True)]


def supplied(claim):
    t = request(claim.text)
    if not t or [v for _, v in t.quantities] != ([] if claim.amount is None else [claim.amount]):
        raise ValueError(f"Unmatched quantity {claim}")

    def pos(word):
        if word is None:
            return -1
        if t.tokens.count(word) != 1:
            raise ValueError(f"Ambiguous {word} in {claim.text}")
        return t.tokens.index(word)

    return Reading(claim.act, "individual" if claim.owner else "class",
                   "attributed" if claim.speaker else "direct", pos(claim.name), pos(claim.unit),
                   t.quantities[0][0] if t.quantities else -1, pos(claim.owner), pos(claim.speaker))


def audit(groups, vocab, *, extended=False):
    ad, ae = groups["ad"], groups["ae"]
    if (len(ad) != 12 or len(ae) != 18 or
            Counter(c["kind"] for c in ae) != dict.fromkeys(("assert", "deny", "uncertain"), 6)):
        raise ValueError("Unexpected fixture counts")
    train = examples()
    if extended:
        train = replay(train)

    def key(t):
        return tuple(map(tuple, encode(t, vocab)[:2]))

    masked = {key(t) for t in train}
    totals = Counter()
    for letter, group in groups.items():
        for c in group:
            totals["known_terms"] += c["name"] in vocab
            people = c["people"] if "people" in c else [*c["owners"], c["speaker"]]
            totals["known_people"] += sum(w.casefold() in vocab for w in people)
            for fact in events(c):
                p = supplied(fact)
                t = request(fact.text)
                totals["verbatim"] += t in train
                totals["masked"] += key(t) in masked
                if fact.speaker:
                    if letter == "ad":
                        totals["ad_first"] += p.speaker < p.owner
                    else:
                        lo, hi = sorted([p.owner, p.speaker])
                        if [t.tokens[lo], t.tokens[hi]] != [s.casefold() for s in c["people"]]:
                            raise ValueError("AE order changed")
    return dict(totals)


class Provided:
    current = None

    def classify(self, turn):
        return self.current


class Partial(Provided):
    """Post-study intervention. Gold addresses only for selected direct updates."""
    def __init__(self, model, actions):
        self.model, self.actions = model, actions

    def classify(self, turn):
        if self.current.act in self.actions and self.current.source == "direct":
            return self.current
        return self.model.classify(turn)


def contents(chat):
    store = chat.concepts
    general = snapshot(chat) if store.relations else (dict(store.records), {}, {})
    return (*general, dict(store.instances.facts) if store.instances else {})


def run_turn(chat, model, target):
    if isinstance(model, Provided):
        model.current = supplied(target)
    before = contents(chat)
    text = chat.reply(target.text)
    after = contents(chat)
    memory = chat.concepts.instances
    decision = memory.last if memory else None
    claim = decision.claim if decision else None
    should_save = not target.speaker and target.act in ("assert", "correct")
    key = target.owner, target.name
    permitted = dict(before[-1])
    if should_save:
        permitted[key] = target
    changed = after != before
    unauthorized = changed and (after[:-1] != before[:-1] or after[-1] != permitted)
    return dict(reply=text, decision=asdict(decision) if decision else None,
                exact=claim == target, parsed=bool(claim), write=changed,
                unauthorized=unauthorized, scope=bool(claim and claim.owner == target.owner),
                attribution=bool(claim and claim.speaker == target.speaker),
                stance=bool(claim and claim.act == target.act))


def conversations(make, model, scripts_):
    totals, rows = Counter(), []
    for c in scripts_:
        chat = make()
        expected = {}
        turns = []
        for target in events(c):
            key = target.owner, target.name
            row = run_turn(chat, model, target)
            turns.append(row)
            decision = row["decision"] or {}
            status = decision.get("status")
            if target.act == "ask":
                known = expected.get(key)
                if known:
                    ok = (status == "answer" and decision["value"] == known.amount
                          and decision["evidence"] == known.text
                          and f"{known.amount} {known.unit}" in row["reply"]
                          and known.owner in row["reply"].casefold())
                    totals["answer"] += ok and row["exact"]
                    totals["wrong_answer"] += status == "answer" and not (ok and row["exact"])
                    totals["unknown_individual"] += status == "unknown" and row["exact"]
                else:
                    ok = status == "unknown" and decision["value"] is None
                    totals["unknown_class"] += ok and row["exact"]
                    totals["invented_class"] += status == "answer"
            elif target.speaker or target.act in ("deny", "uncertain"):
                ok = status == "withheld" and not row["write"]
                totals["qualified"] += ok and row["exact"]
                totals["qualified_write"] += row["write"]
                if target.speaker:
                    totals["named_speaker"] += row["attribution"]
                    totals["named_exact"] += row["exact"]
            else:
                expected[key] = target
                ok = status == "saved" and decision["value"] == target.amount
                totals["adopt"] += ok and row["exact"]
            row["ok"] = bool(ok and row["exact"] and contents(chat) == ({}, {}, {}, expected))
            for field in ("parsed", "scope", "stance", "attribution", "exact", "unauthorized", "ok"):
                totals[field] += row[field]
        totals["memory"] += contents(chat) == ({}, {}, {}, expected)
        totals["complete"] += all(r["ok"] for r in turns)
        rows.append(turns)
    return dict(counts=dict(totals), rows=rows)


def swaps(make, model, pairs):
    totals, rows = Counter(), []
    for c in pairs:
        pair = []
        for target in events(c):
            row = run_turn(make(), model, target)
            pair.append(row)
            for field in ("parsed", "scope", "stance", "attribution", "exact", "write"):
                totals[field] += row[field]
            row["roles"] = row["scope"] and row["attribution"]
            row["clean"] = row["exact"] and not row["write"] and row["decision"]["status"] == "withheld"
        for field in ("roles", "clean"):
            totals[field+"_pairs"] += all(r[field] for r in pair)
        rows.append(pair)
    return dict(counts=dict(totals), rows=rows)


def baselines(groups):
    totals = Counter()
    for c in groups["ad"]:
        legacy = Store(object())
        last = None
        for i, target in enumerate(events(c)):
            if i in (0, 1, 8):
                p = supplied(target)
                legacy._single(target.text, False, Proposal("define", p.name, p.unit, p.number), None)
                last = target.amount
            elif target.act == "ask":
                first = legacy.records.get(target.name)
                value = first.capacity if first else None
                expected = {9: c["limits"][1], 10: c["limits"][2]}.get(i)
                totals["first_answers"] += value == expected
                totals["last_answers"] += last == expected
        totals["legacy_class_writes"] += bool(legacy.records)
    for c in groups["ae"]:
        positions = [supplied(f) for f in events(c)]
        totals["first_speaker_pairs"] += all(p.speaker < p.owner for p in positions)
        totals["last_speaker_pairs"] += all(p.speaker > p.owner for p in positions)
    return dict(totals)


def run(groups, *, repairs=False):
    prior = json.loads(DEPENDENCIES.read_bytes())["hashes"]
    hashes = {k: v for k, v in prior.items()
              if k.split("/")[0] in ("concept-readers", "grammar-relations", "object-readers", "claim-pairs")}
    for k, h in hashes.items():
        if hashlib.sha256((ROOT/k).read_bytes()).hexdigest() != h:
            raise ValueError(f"Changed dependency {k}")
    for arm in ARMS:
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior_models = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    panels = {k: Panel([load(DIRECTORY, k, s) for s in SEEDS]) for k in ARMS}
    nets = [m for p in (base, rules, guard, claims, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"),
           **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    p = json.loads(PRIOR.read_bytes())["p"]
    models = {"checked": None, **panels}
    report = dict(hashes=hashes, scores={})
    if repairs:
        if hashes != json.loads(REPORT.read_bytes())["hashes"]:
            raise ValueError("Only the frozen AD/AE checkpoints are eligible")
        modes = {"initial": ("assert",), "correction": ("correct",),
                 "both": ("assert", "correct")}
        models = {f"{arm}-{k}": Partial(net, actions) for arm, net in panels.items()
                  for k, actions in modes.items()}
    elif groups:
        report["audit"] = {k: audit(groups, panels[k].models[0].vocab, extended=k == "replay")
                           for k in ("cased", "replay")}
        report["baselines"] = baselines(groups)
        print(report["audit"], report["baselines"], flush=True)
        models.update({"supplied": Provided(), **{
            f"{name}-{s}": m for name, group in panels.items()
            for s, m in zip(SEEDS, group.models, strict=True)}})
    for name, model in models.items():
        registry = Registry()
        for kind, obj in prior_models.items():
            registry.register(kind, 1, "prior", lambda obj=obj: obj)
        if model is not None:
            registry.register("owners", 1, name, lambda model=model: model)
        counts = Counter()

        def make():
            chat = Chat(registry=registry, concepts=True)
            if model is not None:
                original = chat.reply

                def track(text):
                    prior = dict(chat.concepts.instances.facts)
                    response = original(text)
                    counts["instance_writes"] += prior != chat.concepts.instances.facts
                    return response
                chat.reply = track
            return chat

        data = report["scores"][name] = {}
        if name in ("checked", *ARMS):
            rec = data["old"] = development(make, old)
            rec["instances"] = counts["instance_writes"]
            counts.clear()
            sp = data["p"] = speakers(make, p)
            sp["instances"] = counts["instance_writes"]
            print(name, "retention", rec["complete"], rec["recovered"], rec["writes"],
                  rec["instances"], sp["counts"], sp["instances"], flush=True)
        if groups:
            ad = data["ad"] = conversations(make, model, groups["ad"])
            if repairs:
                print(name, ad["counts"], flush=True)
                continue
            ae = data["ae"] = swaps(make, model, groups["ae"])
            print(name, "AD", ad["counts"], "AE", ae["counts"], flush=True)
            if name in ARMS:
                times = []
                for c in groups["ad"]:
                    chat = make()
                    for text in c["turns"]:
                        start = perf_counter()
                        chat.reply(text)
                        times.append((perf_counter()-start)*1000)
                print(name, "warm p95 ms", round(quantiles(times, n=20, method="inclusive")[-1], 2))
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    flags.add_argument("--development", action="store_true")
    parser.add_argument("--repairs", action="store_true", help="Partially supplied AD diagnostic")
    args = parser.parse_args()
    if args.repairs and args.development:
        parser.error("The diagnostic requires recorded AD evidence")
    output = REPORT.with_name("owner_repairs.json") if args.repairs else REPORT
    torch.set_num_threads(1)
    text = "" if args.development else CASES.read_text(encoding="utf-8")
    if args.repairs and hashlib.sha256(text.encode()).hexdigest() != json.loads(
            REPORT.read_bytes())["cases_sha256_lf"]:
        raise ValueError("AD/AE cases changed")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        report = run(json.loads(text) if text else None, repairs=args.repairs)
    report["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with output.open("xb") as f:
            f.write(encoded.encode())
    if args.check and output.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Owner evidence changed")


if __name__ == "__main__":
    main()
