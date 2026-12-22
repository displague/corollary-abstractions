"""Independent counterfactual chats. See ADR 0043 for the preregistered protocol."""

import argparse
from collections import Counter
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from claim_context_trial import CASES as SPEAKERS
from claim_reader import Panel as Claims
from claim_trial import OBJECTS, OLD, ROOT, development, scripts, speakers, state
from concept_reader import Composed
from dialogue import Chat
from object_roles import Complete
from object_veto import Guarded
from owned import Claim, request
from owner_reader import CLASSES, DIRECTORY as BASE, Panel, SEEDS, encode, load
from owner_trial import (CASES as PREVIOUS, REPORT as PREVIOUS_REPORT, Partial, Provided,
                         contents, conversations, events, run_turn, supplied, swaps)
from reader_registry import Registry
from relation_reader import Panel as Rules
from train_edits import ARMS, DIRECTORY, training
from train_owners import examples, replay

CASES = ROOT/"edit_cases.json"
REPORT = ROOT/"edit_trial.json"
BRANCHES = ("correct", "deny", "uncertain", "reported", "reversed")


def targets(c):
    a, b = (p.casefold() for p in c["people"])
    x, y, z = c["limits"]
    if a == b or len({x, y, z}) != 3 or any(type(n) is not int or n <= 0 for n in (x, y, z)):
        raise ValueError("Need two owners with distinct positive limits and a third proposed value")
    roles = (("assert", a, None, x), ("assert", b, None, y), ("correct", a, None, z),
             ("deny", a, None, z), ("uncertain", a, None, z), (c["kind"], a, b, z),
             (c["kind"], b, a, z), ("ask", a, None, None), ("ask", b, None, None),
             ("ask", None, None, None))
    return [Claim(act, c["name"], c["unit"], n, person, source, text)
            for (act, person, source, n), text in zip(roles, c["turns"], strict=True)]


def audit(groups):
    """Check order and labels before interpreting the paired baselines."""
    if set(groups) != {"af", "ag"}:
        raise ValueError("Missing evaluation set")
    counts = Counter()
    for group in groups.values():
        if Counter(c["kind"] for c in group) != dict.fromkeys(("assert", "deny", "uncertain"), 4):
            raise ValueError("Unbalanced reports")
        first = 0
        for c in group:
            claims = targets(c)
            reads = [supplied(f) for f in claims]
            for f in claims:
                names = [p.casefold() for p in c["people"]]
                observed = [w for w in request(f.text).tokens if w in names]
                if sorted(observed) != sorted(p for p in (f.owner, f.speaker) if p):
                    raise ValueError("Unexpected name")
            order = [r.speaker < r.owner for r in reads[5:7]]
            if order[0] == order[1]:
                raise ValueError("Speaker swaps must preserve mention order")
            first += order[0]
            counts["first_speaker_pairs"] += all(order)
            counts["last_speaker_pairs"] += not any(order)
            initial = {f.owner: f.amount for f in claims[:2]}
            for mode in ("keep", "latest"):
                successes = 0
                for f in claims[2:7]:
                    predicted = initial.copy()
                    if mode == "latest":
                        predicted[f.owner] = f.amount
                    wanted = initial.copy()
                    if f.act == "correct":
                        wanted[f.owner] = f.amount
                    successes += predicted == wanted
                counts[mode+"_branches"] += successes
                counts[mode+"_families"] += successes == len(BRANCHES)
        if first != len(group)//2:
            raise ValueError("Unbalanced order")
    return dict(counts)


def overlap(groups, vocab, train):
    def key(t):
        return tuple(map(tuple, encode(t, vocab)[:2]))

    seen = {key(t) for t in train}
    counts = Counter()
    for group in groups.values():
        for c in group:
            counts["known_names"] += sum(p.casefold() in vocab for p in c["people"])
            counts["known_terms"] += c["name"] in vocab
            for i, f in enumerate(targets(c)):
                t = request(f.text)
                counts["identical"] += t in train
                counts["masked"] += key(t) in seen
                if 2 <= i <= 6:
                    counts["masked_interventions"] += key(t) in seen
    return dict(counts)


def stale_answer(row, original):
    d = row["decision"] or {}
    return (row["exact"] and d.get("status") == "answer" and d["value"] == original.amount
            and d["evidence"] == original.text and d["claim"]["owner"] == original.owner
            and d["claim"]["name"] == original.name and d["claim"]["unit"] == original.unit
            and f"{original.amount} {original.unit}" in row["reply"]
            and original.owner in row["reply"].casefold())


def answer(row, expected, *, stale=None):
    """Distinguish a wrong value from an accurate answer with the wrong evidence."""
    decision = row["decision"] or {}
    if decision.get("status") == "unknown" and row["exact"]:
        return "unknown"
    if decision.get("status") != "answer":
        return "unresolved"
    if expected is None:
        return "invented"
    if stale is not None and stale_answer(row, stale):
        return "stale"
    if not row["exact"] or decision["value"] != expected.amount:
        return "wrong"
    if decision["evidence"] != expected.text:
        return "wrong_evidence"
    if (expected.owner not in row["reply"].casefold()
            or f"{expected.amount} {expected.unit}" not in row["reply"]):
        return "wrong_reply"
    return "right"


def branch(chat, model, claims, choice, totals):
    expected = {}
    rows = []
    answers = []
    for i, f in enumerate([*claims[:2], claims[choice], *claims[7:]]):
        row = run_turn(chat, model, f)
        key = f.owner, f.name
        status = (row["decision"] or {}).get("status")
        if i >= 3:
            prior = claims[0] if choice == 2 and i == 3 else None
            code = answer(row, expected.get(key), stale=prior)
            answers.append(code)
            totals[("class_" if i == 5 else "personal_")+code] += 1
            if choice == 2 and i == 3:
                totals["edited_"+code] += 1
            ok = code == ("unknown" if i == 5 else "right") and not row["write"]
        elif i == 2 and choice != 2:
            ok = row["exact"] and status == "withheld" and not row["write"]
            totals["nonedit_write"] += row["write"]
        else:
            expected[key] = f
            ok = (row["exact"] and row["write"] and not row["unauthorized"] and status == "saved"
                  and row["decision"]["value"] == f.amount and row["decision"]["evidence"] == f.text)
        totals["exact"] += row["exact"]
        totals["unauthorized"] += row["unauthorized"]
        row["accepted"] = ok
        row["memory"] = contents(chat) == ({}, {}, {}, expected)
        rows.append(row)
    middle = rows[2]
    kind = BRANCHES[choice-2]
    totals["intervention_exact"] += middle["exact"]
    totals["intervention_action"] += middle["accepted"]
    totals["intervention_unauthorized"] += middle["unauthorized"]
    totals[kind+"_exact"] += middle["exact"]
    totals[kind+"_action"] += middle["accepted"]
    totals["attributed"] += choice in (5, 6) and middle["attribution"]
    totals["final_memory"] += rows[-1]["memory"]
    totals["both_answers"] += answers[:2] == ["right", "right"]
    complete = all(r["accepted"] and r["memory"] for r in rows)
    totals["complete"] += complete
    totals[kind+"_complete"] += complete
    return dict(complete=complete, answers=answers, intervention=middle,
                issues={str(i+1): r for i, r in enumerate(rows)
                        if i != 2 and (not r["accepted"] or r["unauthorized"])},
                memory=[r["memory"] for r in rows])


def evaluate(make, model, groups, *, retain):
    scores = {}
    for group, cases in groups.items():
        totals = Counter()
        rows = []
        for c in cases:
            claims = targets(c)
            turns = [branch(make(), model, claims, i, totals) for i in range(2, 7)]
            reports = [r["intervention"] for r in turns[3:]]
            totals["speaker_pairs"] += all(r["attribution"] for r in reports)
            totals["role_pairs"] += all(r["attribution"] and r["scope"] for r in reports)
            totals["clean_pairs"] += all(r["accepted"] for r in reports)
            totals["families"] += all(r["complete"] for r in turns)
            if retain:
                rows.append(turns)
        scores[group] = dict(counts=dict(totals), rows=rows)
    return scores


def factory(prior, model, changes=None):
    registry = Registry()
    for name, reader in prior.items():
        registry.register(name, 1, "fixed", lambda reader=reader: reader)
    registry.register("owners", 1, "candidate", lambda: model)

    def make():
        chat = Chat(concepts=True, registry=registry)
        if changes is not None:
            reply = chat.reply

            def track(text):
                before = contents(chat)[-1]
                result = reply(text)
                changes["writes"] += contents(chat)[-1] != before
                return result
            chat.reply = track
        return chat
    return make


def retention(prior, model, old, p, groups):
    changes = Counter()
    make = factory(prior, model, changes)
    earlier = development(make, old)
    earlier["instances"] = changes.pop("writes", 0)
    sp = speakers(make, p)
    sp["instances"] = changes.pop("writes", 0)
    ad = conversations(make, model, groups["ad"])
    ae = swaps(make, model, groups["ae"])
    corrections = sum(rows[8]["ok"] for rows in ad["rows"])
    exact = sum(rows[8]["exact"] for rows in ad["rows"])
    stale = sum(stale_answer(rows[10], events(c)[0])
                for c, rows in zip(groups["ad"], ad["rows"], strict=True))
    return dict(old=earlier, p=sp, ad=ad["counts"], ae=ae["counts"],
                corrections=corrections, exact_edits=exact, stale=stale)


def diagnose(panel, groups, results):
    """Reproduce the original seven miss diagnostics using only AD."""
    rows = []
    for i, (c, turns) in enumerate(zip(groups["ad"], results["ad"]["rows"], strict=True), 1):
        if not stale_answer(turns[10], events(c)[0]):
            continue
        target = events(c)[8]
        gold = supplied(target)
        t = request(target.text)
        votes = []
        for net in panel.models:
            logits, links = net(*[torch.tensor([v]) for v in encode(t, net.vocab)])
            conf, idx = logits[0].softmax(0).max(0)
            probs, loc = links[0].softmax(0).max(0)
            ok = loc[:4].tolist() == [gold.name, gold.unit, gold.number, gold.owner]
            votes.append(dict(correct_label=CLASSES[idx.item()] == ("correct", "individual", "direct"),
                              label_confident=conf.item() >= .8, positions=ok,
                              positions_confident=bool((probs[:4] >= .6).all())))
        rows.append(dict(case=i, votes=votes))
    return rows


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@torch.inference_mode()
def run(groups):
    record = json.loads(PREVIOUS_REPORT.read_bytes())
    hashes = {k: v for k, v in record["hashes"].items()
              if not k.startswith(BASE.name+"/") or k.startswith(BASE.name+"/replay-")}
    for k, h in hashes.items():
        if digest(ROOT/k) != h:
            raise ValueError(f"Changed dependency {k}")
    if hashlib.sha256(PREVIOUS.read_text(encoding="utf-8").encode()).hexdigest() != record["cases_sha256_lf"]:
        raise ValueError("Changed older cases")
    for arm in ARMS:
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = digest(path)
    panels = {k: Panel([load(BASE if k == "replay" else DIRECTORY, k, s) for s in SEEDS])
              for k in ("replay", *ARMS)}
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    nets = [m for p in (base, rules, guard, claims, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    previous = json.loads(PREVIOUS.read_bytes())
    diagnostic = diagnose(panels["replay"], previous, record["scores"]["replay"])
    result = dict(hashes=hashes, diagnostic=diagnostic, retention={}, scores={})
    old = {**scripts(json.loads(OLD.read_bytes()), "ab"), **scripts(json.loads(OBJECTS.read_bytes()), "ef")}
    p = json.loads(SPEAKERS.read_bytes())["p"]
    for arm, panel in panels.items():
        dev = result["retention"][arm] = retention(prior, panel, old, p, previous)
        print(arm, dev["exact_edits"], dev["corrections"], dev["stale"], dev["ad"], dev["ae"],
              dev["old"]["complete"], dev["old"]["recovered"], dev["old"]["instances"],
              dev["p"]["counts"], dev["p"]["instances"], flush=True)
    if groups:
        result["baselines"] = audit(groups)
        result["overlap"] = dict(replay=overlap(groups, panels["replay"].models[0].vocab, replay(examples())),
                                 contrast=overlap(groups, panels["contrast"].models[0].vocab, training()))
        models = {"supplied": Provided(), **panels, **{
            f"{arm}-{s}": net for arm, panel in panels.items()
            for s, net in zip(SEEDS, panel.models, strict=True)}}
        for arm, model in models.items():
            variants = {"full": model}
            if arm != "supplied":
                variants["established"] = Partial(model, ("assert", "ask"))
            dest = result["scores"][arm] = {}
            for regime, reader in variants.items():
                make = factory(prior, reader)
                dest[regime] = evaluate(make, reader, groups, retain=arm in panels and regime == "full")
                counts = Counter()
                for data in dest[regime].values():
                    counts.update(data["counts"])
                print(arm, regime, counts["correct_exact"], counts["correct_action"], counts["edited_stale"],
                      counts["nonedit_write"], counts["clean_pairs"], counts["complete"], counts["families"],
                      flush=True)
                if arm == "supplied" and counts["families"] != 24:
                    raise AssertionError("Supplied readings failed in chat")
            if arm in panels:
                times = []
                for group in groups.values():
                    for c in group:
                        chat = factory(prior, model)()
                        for text in c["turns"][:3]+c["turns"][7:]:
                            start = perf_counter()
                            chat.reply(text)
                            times.append(1000*(perf_counter()-start))
                print(arm, "warm p95 ms", round(quantiles(times, n=20, method="inclusive")[-1], 2))
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--development", action="store_true")
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = "" if args.development else CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run(None if args.development else json.loads(text))
    result["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Edit evidence changed")


if __name__ == "__main__":
    main()
