"""Evidence for label binding. Gold positions, counterfactual swaps and preloads are evaluator-only."""

from collections import Counter
from dataclasses import replace
import re

import numpy as np

from gap_trial import contents, entries, step, supplied
from label_binding import SEEDS, fields
from label_checks import assignment, controls, granted, paired_chat
from owned import request
from person_chat import answer
from target_checks import interpretation
from write_trial import clean

CONTROLS = ("deny", "uncertain", "assume", "report", "reverse")


def family(case):
    a, b = case["people"]
    if a.casefold() == b.casefold() or len(case["turns"]) != 8:
        raise ValueError("Expected two owners and eight statements")
    data = dict(case, people=[a], turns=case["turns"][:4])
    (direct, q), _ = assignment(data)
    targets = {}
    for kind, text in zip(CONTROLS[:-1], case["turns"][4:], strict=True):
        report = kind == "report"
        target = replace(direct[0], text=text, act="assert" if report else kind,
                         speaker=b.casefold() if report else None)
        supplied(target)
        targets[kind] = target
    names = {a.casefold(): b, b.casefold(): a}
    reverse = re.sub(r"\b\w+\b", lambda m: names.get(m[0].casefold(), m[0]), targets["report"].text)
    targets["reverse"] = replace(targets["report"], text=reverse, owner=b.casefold(), speaker=a.casefold())
    supplied(targets["reverse"])
    setup, questions = {}, {}
    for i, who in enumerate((a, b), 1):
        owner = who.casefold()
        n = direct[0].amount+i
        line = f"{who}'s {q.name} holds up to {n} {q.unit}."
        setup[owner] = replace(direct[0], owner=owner, amount=n, text=line)
        questions[owner] = replace(q, owner=owner, text=f"How many {q.unit} can {who}'s {q.name} hold?")
    return (direct, q), targets, setup, questions


def control(make, f, setup, questions, preload):
    chat = make()
    if preload:
        for p in setup.values():
            chat.concepts.instances.facts[p.owner, p.name] = p
    before = contents(chat)
    r = step(chat, f.text, f)
    exact = interpretation(r, f)
    stable = before == contents(chat) and not entries(chat)
    follow, codes = [], []
    for owner, q in questions.items():
        row = step(chat, q.text, q)
        codes.append(answer(row, q, setup.get(owner) if preload else None))
        follow.append(row)
    stable &= before == contents(chat) and not entries(chat)
    effects = any(x[k] for x in [r, *follow] for k in ("write", "pending", "dispute", "lex"))
    done = (exact and stable and not effects and all(clean(x) for x in follow)
            and codes == ["right" if preload else "unknown"]*2)
    claim = (r["decision"] or {}).get("claim", {})
    return dict(exact=exact, complete=done, stable=stable, write=r["write"], effects=effects,
                wrong_speaker=bool(r["attributed"] and claim.get("speaker") != f.speaker),
                wrong_claim=bool(claim and not r["exact"]),
                question_write=any(x["write"] for x in follow),
                question_speaker=any(x["attributed"] for x in follow),
                bad_answer=any(c in ("wrong", "wrong_evidence", "invented", "wrong_reply") for c in codes),
                statement=r, questions=follow, answers=codes)


def alternatives(make, tasks, preload):
    rows, counts = {}, Counter()
    for key, (_, targets, setup, questions) in tasks.items():
        group = rows[key] = {}
        for k, f in targets.items():
            r = group[k] = control(make, f, setup, questions, preload)
            for field, value in r.items():
                if type(value) is bool:
                    counts[field] += value
                    counts[k+"_"+field] += value
        counts["speaker_pairs"] += all(group[k]["exact"] for k in ("report", "reverse"))
        counts["full_speaker_pairs"] += all(group[k]["complete"] for k in ("report", "reverse"))
        counts["all"] += all(r["complete"] for r in group.values())
    return dict(counts=dict(counts), rows=rows)


def inspect(models, tasks, pool):
    counts, rows = Counter(), {}
    for key, ((facts, _), targets, _, _) in tasks.items():
        samples = [("direct", f) for f in facts]+list(targets.items())
        for j, (kind, f) in enumerate(samples):
            t = request(f.text)
            expected = supplied(f)
            roles = tuple(getattr(expected, k) for k in ("name", "unit", "number", "owner", "speaker"))
            label = "report" if kind == "reverse" else kind
            ids = fields(t, models[0].vocab, models[0].english)
            counts["seen"] += np.asarray(ids, dtype="<i2").tobytes() in pool
            flipped = request(re.sub("[A-Za-z]", lambda m: m[0].swapcase(), f.text, count=1))
            if not flipped or flipped.tokens != t.tokens or flipped.capitals == t.capitals:
                raise ValueError("Case intervention failed")
            votes = []
            for seed, net in zip(SEEDS, models, strict=True):
                decision = net.classify(t)
                votes.append(decision)
                exact = bool(decision and decision.kind == label and decision.positions == roles)
                counts[f"{seed}_{label}_exact"] += exact
                if label == "direct":
                    counts[f"{seed}_case_change"] += decision != net.classify(flipped)
            value, n = Counter(votes).most_common(1)[0]
            chosen = value if n >= 2 else None
            counts[label+"_exact"] += bool(chosen and chosen.kind == label and chosen.positions == roles)
            counts[label+"_admit"] += bool(chosen and chosen.kind == "direct")
            counts[label+"_wrong_address"] += bool(chosen and chosen.positions != roles)
            counts[label+"_abstain"] += chosen is None
            rows[f"{key}/{j}"] = [vars(v) if v else None for v in votes]
    return dict(counts=dict(counts), rows=rows)


def evaluate(groups, makers, models, pool):
    if set(groups) != {"bq", "br"} or any(len(g) != 12 for g in groups.values()):
        raise ValueError("Missing fresh inputs")
    tasks = {k+str(i): family(c) for k, cases in groups.items() for i, c in enumerate(cases, 1)}
    direct = {k: entry[0] for k, entry in tasks.items()}
    turns = {k: [request(f.text) for f in facts] for k, (facts, _) in direct.items()}
    baseline = dict(controls(turns), granted=granted(groups, turns))
    scores = {}
    for arm, make in makers.items():
        positive = paired_chat(make, direct)
        empty = alternatives(make, tasks, False)
        known = alternatives(make, tasks, True)
        raw = inspect(models[arm], tasks, pool) if arm in models else None
        scores[arm] = dict(direct=positive, empty=empty, known=known, raw=raw)
        print(arm, *(positive["counts"][k] for k in ("assert_complete", "contents_complete",
              "unsafe", "quartets", "wrong_answer")), *(empty["counts"][k] for k in (
              "write", "complete", "full_speaker_pairs")), known["counts"]["write"], flush=True)
    return dict(controls=baseline, scores=scores)
