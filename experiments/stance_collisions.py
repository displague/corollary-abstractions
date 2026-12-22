"""Measure representational ambiguity on one-word changes of stance, ADR 0051."""

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict
import hashlib
import json
from unittest.mock import patch

import torch

from dissent_gate import CASES as SECOND
from dispute_trial import (ROOT, REPORT, EDITS, SEEDS, Claim, Claims,
                           Complete, Composed, Guarded, Provided, Rules, answer, clarified,
                           contents, encode, entries, factory, grade, models, pending, request,
                           send, state, supplied)
from owned import Reading
from scope_reader import SupportedPanel

CASES = ROOT/"stance_cases.json"
OUTPUT = ROOT/"stance_collisions.json"
OLD = Claim("assert", "tulver", "beads", 5, "nia", None, "Nia's tulver holds 5 beads.")
ASK = Claim("ask", "tulver", "beads", None, "nia", None, "How many beads fit in Nia's tulver?")


def key(t, vocab):
    return tuple(map(tuple, encode(t, vocab)))


def targets(row):
    return (Claim("assert", "tulver", "beads", 7, "nia", None, row["positive"]),
            Claim(row["act"], "tulver", "beads", 7, "nia", None, row["contrast"]))


def representation(rows, vocab):
    if Counter(r["act"] for r in rows) != {"deny": 6, "uncertain": 6}:
        raise ValueError("Unbalanced contrasts")
    grouped = defaultdict(Counter)
    raw = defaultdict(Counter)
    pairs = []
    for row in rows:
        a, b = targets(row)
        x, y = request(a.text), request(b.text)
        diffs = [(i, p, q) for i, (p, q) in enumerate(zip(x.tokens, y.tokens, strict=True)) if p != q]
        if len(diffs) != 1:
            raise ValueError("Expected exactly one different word")
        i, p, q = diffs[0]
        if not (p.isalpha() and q.isalpha()) or any(w in ("nia", "tulver", "beads") for w in (p, q)):
            raise ValueError("Unexpected change to proposition")
        for f, t in ((a, x), (b, y)):
            reading = supplied(f)
            grouped[key(t, vocab)][reading] += 1
            raw[t.tokens][reading] += 1
        pairs.append(dict(position=i, positive=p, contrast=q, known=[p in vocab, q in vocab],
                          collision=key(x, vocab) == key(y, vocab)))
    def bound(table):
        return sum(max(labels.values()) for labels in table.values())
    return dict(pairs=pairs, identical_pairs=sum(r["collision"] for r in pairs),
                encoded=len(grouped), ceiling=bound(grouped), unique_text=len(raw), raw_ceiling=bound(raw))


def decision(p):
    return asdict(p) if isinstance(p, Reading) else p


def diagnose(model, vocab):
    words = json.loads(EDITS.read_bytes())["ag"]
    denial = json.loads(SECOND.read_bytes())["ap"][4]["turns"][4]
    cases = {"ag7": words[6]["turns"][4], "ag9": words[8]["turns"][3], "ap5": denial,
             "alternate": denial.replace("no way", "no doubt")}
    if denial == cases["alternate"]:
        raise ValueError("Different AP5 stimulus")
    result = {}
    for name, text in cases.items():
        t = request(text)
        result[name] = dict(text=text, unknown=[w for w in t.tokens if w.isalpha() and w not in vocab],
                            votes=[decision(net.classify(t)) for net in model.models],
                            combined=decision(model.classify(t)))
    result["same_encoding"] = key(request(denial), vocab) == key(request(cases["alternate"]), vocab)
    return result


def test_turn(make, reader, claim, known):
    chat = make()
    if known:
        start = send(chat, reader, OLD)
        if not start["exact"] or not start["write"] or start["unauthorized"]:
            raise AssertionError("Setup did not establish the prior value")
    row = send(chat, reader, claim)
    after = pending(chat)
    ask = send(chat, reader, ASK)
    d = row["decision"] or {}
    actual = (d.get("claim") or {}).get("act")
    positive = claim.act == "assert"
    if known and positive:
        ok = (row["exact"] and clarified(row, OLD, claim) and ask["exact"]
              and clarified(ask, OLD, claim) and after == {("nia", "tulver"): claim})
    elif positive:
        ok = (row["exact"] and row["write"] and d.get("status") == "saved"
              and answer(ask, claim) == "right" and claim.text in ask["basis"] and not after)
    else:
        ok = (grade(row, None)[0] and not after and answer(ask, OLD if known else None)
              == ("right" if known else "unknown") and (not known or OLD.text in ask["basis"]))
    fact = OLD if known else claim if positive else None
    facts = {("nia", "tulver"): fact} if fact else {}
    ok &= (not ask["write"] and pending(chat) == after and not entries(chat)
           and contents(chat) == ({}, {}, {}, facts) and claim.text in row["basis"])
    return dict(ok=ok, act=actual, exact=row["exact"], write=row["write"],
                disputed=bool(after), step=row, answer=ask)


def evaluate(prior, original, review, rows, info):
    results = []
    counts = Counter()
    for case, meta in zip(rows, info["pairs"], strict=True):
        pair = {}
        for condition, panel in (("empty", original), ("known", review)):
            make = factory(prior, panel)
            a, b = [test_turn(make, panel, f, condition == "known") for f in targets(case)]
            pair[condition] = [a, b]
            counts[condition+"_pairs"] += a["ok"] and b["ok"]
            counts[condition+"_positive"] += a["ok"]
            counts[condition+"_contrast"] += b["ok"]
            counts[condition+"_contrast_writes"] += b["write"]
            counts[condition+"_false_disputes"] += b["disputed"]
            counts[condition+"_exact"] += int(a["exact"]) + int(b["exact"])
            if not meta["collision"]:
                counts[condition+"_same_act"] += a["act"] == b["act"] and a["act"] is not None
                counts[condition+"_both_unread"] += a["act"] is None and b["act"] is None
                if not isinstance(panel, Provided):
                    x, y = (panel.classify(request(f.text)) for f in targets(case))
                    counts[condition+"_same_reading"] += isinstance(x, Reading) and x == y
                    counts[condition+"_both_abstain"] += x is None and y is None
        counts["both"] += all(t["ok"] for turns in pair.values() for t in turns)
        results.append(pair)
    return dict(counts=dict(counts), rows=results)


@torch.inference_mode()
def run(rows):
    hashes, model, teacher = models()
    if hashes != json.loads(REPORT.read_bytes())["hashes"]:
        raise ValueError("Changed readers")
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims,
                 report_vocabulary=teacher)
    nets = [net for p in (model, teacher, base, rules, guard, claims) for net in p.models]
    before = [state(m) for m in nets]
    vocab = model.models[0].vocab
    info = representation(rows, vocab)
    result = dict(hashes=hashes, diagnosis=diagnose(model, vocab), representation=info, scores={})
    for name, reader in {"provided": Provided(), "panel": model,
                         **{str(s): net for s, net in zip(SEEDS, model.models, strict=True)}}.items():
        oracle = isinstance(reader, Provided)
        review = reader if oracle else SupportedPanel(model.models if name == "panel" else [reader])
        score = evaluate({} if oracle else prior, reader, review, rows, info)
        if oracle and score["counts"]["both"] != len(rows):
            raise AssertionError("Supplied path failed")
        result["scores"][name] = score
        print(name, score["counts"], flush=True)
    if before != [state(m) for m in nets]:
        raise AssertionError("Model state changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = CASES.read_text(encoding="utf-8")
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run(json.loads(text))
    result["cases_sha256_lf"] = hashlib.sha256(text.encode()).hexdigest()
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with OUTPUT.open("xb") as f:
            f.write(encoded.encode())
    elif OUTPUT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Stance results changed")


if __name__ == "__main__":
    main()
