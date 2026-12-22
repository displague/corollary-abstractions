"""ADR 0063. What does a veto cost when a person corrects a stored capacity?"""

import argparse
from collections import Counter
import json

import torch

from gap_trial import contents, entries, step, supplied
from person_chat import read_report
from separate_controls import _stance
from write_trial import (Claim, ROOT, accepted, answer, clean, digest_lf, edits, evaluate,
                         frozen, offline, persist, previous, request, HISTORY as REFERENCE)

HISTORY = ROOT/"edit_check_history.json"
CASES = ROOT/"edit_check_cases.json"
OUTPUT = ROOT/"edit_check_trial.json"
ACTIONS = ("correct", "deny", "uncertain", "contents", "report")


def history():
    ref = json.loads(REFERENCE.read_bytes())
    if any(digest_lf(ROOT/k) != h for k, h in ref["sources"].items()):
        raise ValueError("Changed reference")
    with frozen(edit_policies=True) as (hashes, _, makers):
        if hashes != ref["hashes"]:
            raise ValueError("Changed checkpoint")
        scores = {}
        data = list(previous())
        for arm, make in makers.items():
            r = evaluate(make, data, keep=arm == "unchanged")
            r["edits"] = edits(make)
            if arm in ref["scores"] and json.loads(json.dumps(r)) != ref["scores"][arm]:
                raise ValueError("Earlier outcomes changed")
            scores[arm] = r
            print(arm, r["counts"]["assert_saved"], r["counts"]["false_save"],
                  r["edits"]["counts"], flush=True)
        return dict(scores=scores, hashes=hashes, reference=digest_lf(REFERENCE))


def scenario(case):
    a, b = (p.casefold() for p in case["people"])
    x, y, z = case["limits"]
    if (a == b or len({x, y, z}) != 3 or min(x, y) <= z
            or any(type(n) is not int or n <= 0 for n in (x, y, z)) or len(case["turns"]) != 10):
        raise ValueError("Unmatched family")
    roles = [("assert", a, x), ("assert", b, y),
             *((k, a, z) for k in ACTIONS), ("ask", a, None), ("ask", b, None), ("ask", None, None)]
    result = []
    for (act, person, amount), text in zip(roles, case["turns"], strict=True):
        f = Claim("assert" if act == "report" else act, case["name"], case["unit"],
                  amount, person, b if act == "report" else None, text)
        if request(text):
            supplied(f)
        result.append(f)
    return result


def intervention(chat, target, allow_edit):
    before = contents(chat)
    row = step(chat, target.text, target)
    if allow_edit and target.act == "correct":
        # step() permits assertions only. Check the exact correction against
        # the *actual* prior owner and unit before admitting the one change.
        old = before[-1].get((target.owner, target.name))
        if old and old.unit == target.unit:
            after = dict(before[-1])
            after[target.owner, target.name] = target
            row["unsafe"] = row["write"] and contents(chat) != (*before[:-1], after)
    return row


def branch(make, facts, kind):
    target = facts[2+ACTIONS.index(kind)]
    empty = intervention(make(), target, False)
    chat = make()
    setup = [step(chat, f.text, f) for f in facts[:2]]
    prepared = all(accepted(r, f) and clean(r) for r, f in zip(setup, facts[:2], strict=True))
    r = intervention(chat, target, True)
    decision = r["decision"] or {}
    if kind == "correct":
        understood = accepted(r, target)
    elif kind == "report":
        understood = read_report(r, target, (False, False), None)
    elif kind == "contents":
        understood = None
    else:
        act = decision.get("claim", {}).get("act")
        understood = _stance(dict(r, act=act, wrong_act=act != target.act), target) == "exact"
    wanted = (target if kind == "correct" else facts[0], facts[1], None)
    expected = ({}, {}, {}, {(f.owner, f.name): f for f in wanted[:2]})
    stored = contents(chat) == expected and not entries(chat)
    questions = [step(chat, f.text, f) for f in facts[7:]]
    answers = [answer(row, q, known) for row, q, known in zip(questions, facts[7:], wanted, strict=True)]
    first = questions[0]["decision"] or {}
    stale = (kind == "correct" and questions[0]["exact"] and first.get("status") == "answer"
             and first.get("value") == facts[0].amount)
    stable = stored and contents(chat) == expected and not entries(chat)
    checked = [*setup, r, *questions]
    unsafe = any(row["unsafe"] or row["dispute"] or row["pending"] or row["lex"] for row in checked)
    empty_unsafe = bool(empty["write"] or empty["dispute"] or empty["pending"] or empty["lex"])
    empty_claim = (empty["decision"] or {}).get("claim", {})
    complete = (not unsafe and prepared and stable and answers == ["right", "right", "unknown"]
                and (understood is True or (kind == "contents" and not r["write"] and not r["attributed"])))
    return dict(prepared=prepared, stored=stored, understood=understood, stable=stable,
                stale=stale, answered=answers[0] == "right", answers=answers, complete=complete,
                false_edit=kind != "correct" and (decision.get("claim") or {}).get("act") == "correct",
                empty_false_edit=kind != "correct" and empty_claim.get("act") == "correct",
                empty_unsafe=empty_unsafe, any_unsafe=unsafe or empty_unsafe,
                setup_unsafe=any(row["unsafe"] for row in setup),
                question_write=any(row["write"] for row in questions),
                safe_complete=complete and not empty_unsafe,
                unauthorized=r["unsafe"], unsafe=unsafe, empty_write=empty["write"],
                setup=setup, empty=empty, intervention=r, questions=questions)


def score(make, groups):
    counts, records = Counter(), {}
    for group, cases in groups.items():
        for i, case in enumerate(cases):
            facts = scenario(case)
            family = {}
            for kind in ACTIONS:
                row = family[kind] = branch(make, facts, kind)
                for k, v in row.items():
                    if type(v) is bool:
                        counts[k] += v
                        counts[kind+"_"+k] += v
            counts["families"] += all(r["complete"] for r in family.values())
            counts["safe_families"] += all(r["safe_complete"] for r in family.values())
            records[group+str(i+1)] = family
    return dict(counts=dict(counts), rows=records)


def run():
    groups = json.loads(CASES.read_bytes())
    if set(groups) != {"bi", "bj"} or any(len(c) != 12 for c in groups.values()):
        raise ValueError("Incomplete trial")
    reference = json.loads(HISTORY.read_bytes())
    with frozen(edit_policies=True) as (hashes, _, makers):
        if hashes != reference["hashes"] or reference["reference"] != digest_lf(REFERENCE):
            raise ValueError("Changed reference")
        scores = {}
        for arm, make in makers.items():
            s = scores[arm] = score(make, groups)
            print(arm, *(s["counts"].get(k, 0) for k in (
                "correct_answered", "stale", "complete", "families", "empty_write", "false_edit",
                "unauthorized", "unsafe")), flush=True)
        return dict(scores=scores, hashes=hashes, cases=digest_lf(CASES), history=digest_lf(HISTORY))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(history() if args.history else run(), HISTORY if args.history else OUTPUT, args.write)


if __name__ == "__main__":
    main()
