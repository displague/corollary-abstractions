"""Frozen reader audit. Separate position loss from joint attribution and stance."""

import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import json
from unittest.mock import patch

import torch

from claim_reader import Panel as Claims
from concept_reader import Composed
from edit_trial import BASE, CASES, DIRECTORY, REPORT, ROOT, SEEDS, audit, digest, factory, targets
from object_roles import Complete
from object_veto import Guarded
from owned import Claim, Reading, interpret, request
from owner_reader import CLASSES, Panel, encode, load
from owner_trial import Partial, run_turn, supplied
from relation_reader import Panel as Rules
from relation_trial import state

OUTPUT = ROOT/"report_probe.json"


def controlled(tentative, modal):
    """Lexical contrasts on the same named pair. Items here are repeated measures."""
    for plain, hedged in (("says", "thinks"), ("reports", "suspects"), ("said", "guessed"),
                          ("claims", "believes")):
        verb = hedged if tentative else plain
        for action in ("hold", "fit", "carry"):
            pair = []
            for early in (True, False):
                speaker, owner = ("Zara", "Milo") if early else ("Milo", "Zara")
                fact = f"{owner}'s glippet {'might' if modal else 'can'} {action} 8 eggs"
                text = f"{speaker} {verb} {fact}." if early else f"{fact}, {speaker} {verb}."
                act = "uncertain" if tentative or modal else "assert"
                pair.append(Claim(act, "glippet", "eggs", 8, owner.lower(), speaker.lower(), text))
            yield pair


def setup(f):
    if f.amount in (31, 32):
        raise ValueError("The new amount must differ from both prior records")
    for name, n in zip(sorted([f.owner, f.speaker]), (31, 32), strict=True):
        yield Claim("assert", f.name, f.unit, n, name, None,
                    f"{name.capitalize()}'s {f.name} holds {n} {f.unit}.")


def parts(model, fact):
    """Oracle component scores use the same softmaxes as owner_reader.Reader."""
    gold = supplied(fact)
    if min(gold.name, gold.unit, gold.number, gold.owner, gold.speaker) < 0:
        raise ValueError("Need all five addresses")
    turn = request(fact.text)
    logits, links = model(*[torch.tensor([v]) for v in encode(turn, model.vocab)])
    if not torch.isfinite(logits).all() or not torch.isfinite(links).all():
        raise ValueError("Invalid votes")
    score, label = logits[0].softmax(0).max(0)
    pred = CLASSES[label.item()]
    prob, pos = links[0].softmax(0).max(0)
    true_label = (gold.act, gold.scope, gold.source)
    predicted = Reading(*true_label, *pos.tolist())
    high = bool((prob >= .60).all())
    confident = bool(score >= .80)
    label_match = pred == true_label and confident
    address_match = high and interpret(turn, predicted, fact.text) == fact
    exact = model.classify(turn) == gold
    if exact != (label_match and address_match):
        raise AssertionError("Split vote disagrees with intact reading")
    return dict(label=pred, confident=confident, action=label_match,
                positions=pos.tolist(), high=high, addresses=address_match, exact=exact)


def majority(votes, key):
    return 2*sum(v[key] for v in votes) > len(votes)


def raw_vote(model, row):
    t = request(row["text"])
    p = model.classify(t)
    claim = interpret(t, p, row["text"]) if isinstance(p, Reading) else None
    if (asdict(claim) if claim else None) != row["proposal"]:
        raise ValueError("Validated proposal differs from chat")
    if p is None:
        return "abstained", None
    if p == "other":
        return "delegated", p
    if not claim:
        return "invalid", asdict(p)
    return ("exact" if row["exact"] else "wrong"), asdict(p)


def details(report, panels):
    """Decompose missing claims without changing the original recorded results."""
    from train_edits import training
    if json.loads(OUTPUT.read_bytes()) != json.loads(json.dumps(report)):
        raise ValueError("Original probe changed")
    support = {}
    data = training()
    for word in ("can", "might", "could", "may", "thinks", "suspects", "guessed", "believes", "reports"):
        support[word] = dict(Counter("/".join(CLASSES[y[0]] or ("other",))
                                     for t, y in data.items() if word in t.tokens))
    audit = {}
    for name, panel in panels.items():
        audit[name] = {}
        for label, cell in report["scores"][name].items():
            rows = [raw_vote(panel, row) for pair in cell["rows"] for row in pair]
            audit[name][label] = dict(counts=dict(Counter(k for k, _ in rows)), rows=rows)
    return dict(parent_sha256_lf=hashlib.sha256(OUTPUT.read_text(encoding="utf-8").encode()).hexdigest(),
                generated_requests=support, raw=audit)


def investigate(prior, panel, pairs):
    assisted = Partial(panel, ("assert",))
    make = factory(prior, assisted)
    counts = Counter()
    rows = []
    for pair in pairs:
        readings = [supplied(f) for f in pair]
        if len(pair) != 2 or {r.speaker < r.owner for r in readings} != {True, False}:
            raise ValueError("Expected fixed mention order")
        a, b = pair
        if ((a.owner, a.speaker, a.name, a.amount, a.unit, a.act)
                != (b.speaker, b.owner, b.name, b.amount, b.unit, b.act)):
            raise ValueError("Pair is not a reversal")
        sample = []
        for fact in pair:
            votes = [parts(m, fact) for m in panel.models]
            # In both paths, only initial direct declarations can be supplied.
            empty = run_turn(make(), assisted, fact)
            chat = make()
            for initial in setup(fact):
                row = run_turn(chat, assisted, initial)
                if not row["exact"] or not row["write"] or row["unauthorized"]:
                    raise AssertionError("Setup failed")
            known = run_turn(chat, assisted, fact)
            if known["exact"] != empty["exact"] or known["exact"] != majority(votes, "exact"):
                raise AssertionError("Unexpected disagreement between proposal and chat")
            record = dict(text=fact.text, votes=votes, action=majority(votes, "action"),
                          addresses=majority(votes, "addresses"), exact=known["exact"],
                          clean=all(r["exact"] and not r["write"] and r["decision"]["status"] == "withheld"
                                    for r in (empty, known)),
                          empty_write=empty["write"], known_write=known["write"],
                          proposal=(known["decision"] or {}).get("claim"))
            sample.append(record)
            for field in ("action", "addresses", "exact", "clean", "empty_write", "known_write"):
                counts[field] += record[field]
            counts["missing"] += record["proposal"] is None
            counts["wrong"] += bool(record["proposal"]) and not record["exact"]
        for field in ("action", "addresses", "clean"):
            counts[field+"_pairs"] += all(r[field] for r in sample)
        rows.append(sample)
    return dict(counts=dict(counts), rows=rows)


@torch.inference_mode()
def run(*, with_details=False):
    parent = json.loads(REPORT.read_bytes())
    for path, h in parent["hashes"].items():
        if digest(ROOT/path) != h:
            raise ValueError("Unexpected checkpoint")
    text = CASES.read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != parent["cases_sha256_lf"]:
        raise ValueError("Changed cases")
    groups = json.loads(text)
    audit(groups)
    cells = {"earlier": [targets(c)[5:7] for cs in groups.values() for c in cs if c["kind"] == "uncertain"],
             "plain": list(controlled(False, False)), "attitude": list(controlled(True, False)),
             "modal": list(controlled(False, True)), "both": list(controlled(True, True))}
    result = dict(parent_sha256_lf=hashlib.sha256(REPORT.read_text(encoding="utf-8").encode()).hexdigest(),
                  scores={})
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    panels = {name: Panel([load(BASE if name == "replay" else DIRECTORY, name, s) for s in SEEDS])
              for name in ("replay", "contrast", "marginal")}
    nets = [m for p in (base, rules, guard, claims, *panels.values()) for m in p.models]
    before = [state(m) for m in nets]
    for name, panel in panels.items():
        data = result["scores"][name] = {}
        for label, pairs in cells.items():
            data[label] = investigate(prior, panel, pairs)
            counts = data[label]["counts"]
            print(name, label, *(counts[k] for k in ("action", "addresses", "exact", "wrong", "missing",
                                                       "clean_pairs", "empty_write", "known_write")))
    if with_details:
        result = details(result, panels)
    if before != [state(m) for m in nets]:
        raise AssertionError("Parameters changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group(required=True)
    flags.add_argument("--write", action="store_true")
    flags.add_argument("--check", action="store_true")
    parser.add_argument("--details", action="store_true", help="Read raw proposals and count training support")
    args = parser.parse_args()
    output = OUTPUT.with_name("report_details.json") if args.details else OUTPUT
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run(with_details=args.details)
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with output.open("xb") as f:
            f.write(encoded.encode())
    elif output.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Report audit changed")


if __name__ == "__main__":
    main()
