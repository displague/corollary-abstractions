"""ADR 0074. Replay matched meaning and full conversation across two sentence orders."""

import argparse
from collections import Counter
from dataclasses import asdict
import json

import numpy as np
import torch

import amount_attention as new
import binding_checks
import binding_trial
from gap_trial import step, supplied
import label_binding
import label_trial
from owned import Claim, request
from person_history import Registry, digest, factory, offline, persist
import qualifier_checks as checks
from qualifier_lengths import diagnostic
from qualifier_order import swap
import qualifier_reader as old
import qualifier_trial as previous
from target_trial import ROOT, digest_lf
import train_amount

CASES = ROOT/"amount_cases.json"
HISTORY = ROOT/"amount_history.json"
OUTPUT = ROOT/"amount_trial.json"
BASE = "sentence"
ARMS = (BASE, *new.ARMS)


def features(turn, arm, net):
    if arm == BASE:
        return old.encode(turn, net.vocab, net.english, BASE)
    return new.encode(turn, net.vocab, net.english, arm)[0]


def controls(make, models, arm):
    """Cross-sentence dependencies deliberately violate the independence assumption."""
    fact = "Mira's neldin holds up to 9 pins."
    cases = {"plain": "", "assume": "Suppose the following is true. ",
             "uncertain": "I'm uncertain about the following statement. ",
             "report": "Ravi said the following. ", "deny": "The following statement is false. "}
    rows = {}
    plain = features(request(fact), arm, models[0])
    for key, prefix in cases.items():
        text = prefix+fact
        turn = request(text)
        chat = make()
        votes = [m.classify(turn) for m in models]
        expected = Claim("assert", "neldin", "pins", 9, "mira", None, text) if key == "plain" else None
        statement = step(chat, text, expected)
        question = step(chat, "How many pins can Mira's neldin hold?")
        rows[key] = dict(text=text, identical=features(turn, arm, models[0]) == plain,
                         votes=[asdict(v) if v else None for v in votes],
                         saved=statement["write"], statement=statement, question=question)
    return rows


def raw(arm, models, tasks, pool, *, keep_unreadable=False):
    counts, rows = Counter(), {}
    for key, ((facts, _), targets, _, _) in tasks.items():
        for kind, fact in zip(checks.CONTROLS, facts, strict=True):
            pair = rows[key+"/"+kind] = []
            for label, claim in (("direct", fact), ("report" if kind == "reverse" else kind, targets[kind])):
                turn = request(claim.text)
                if turn is None and keep_unreadable:
                    counts["unreadable"] += 1
                    pair.append(dict(target=None, exact=False, votes=[None]*len(models)))
                    continue
                readings = [m.classify(turn) for m in models]
                expected = supplied(claim)
                target = new.Binding(label, tuple(getattr(expected, k) for k in old.ROLES))
                value, n = Counter(readings).most_common(1)[0]
                winner = value if n*2 > len(readings) else None
                code = features(turn, arm, models[0])
                counts["seen"] += np.asarray(code, dtype="<i2").tobytes() in pool
                counts[label+"_exact"] += winner == target
                pair.append(dict(target=asdict(target), exact=winner == target,
                                 votes=[asdict(v) if v else None for v in readings]))
            if kind != "reverse":
                counts["original_pairs"] += all(r["exact"] for r in pair)
                for i, seed in enumerate(new.SEEDS):
                    counts[str(seed)+"_pairs"] += all(
                        r["target"] is not None and r["votes"][i] == r["target"] for r in pair)
    return dict(counts=dict(counts), rows=rows)


def run_order(groups, makers, panels, pools):
    tasks = {group+str(i): checks.family(case) for group, cases in groups.items()
             for i, case in enumerate(cases, 1)}
    result = dict(lengths=diagnostic(groups), controls=checks.controls(tasks), scores={})
    for arm, make in makers.items():
        a = binding_checks.alternatives(make, tasks, False)
        b = binding_checks.alternatives(make, tasks, True)
        direct = checks.direct_chat(make, tasks, a)
        score = result["scores"][arm] = dict(direct=direct, empty=a, known=b,
                                               raw=raw(arm, panels[arm], tasks, pools[arm]))
        previous.print_summary("fresh", arm, score)
    return result


def paired(one, two):
    """Original alternatives including follow-ups in both orders. Swaps are extra."""
    def outcomes(score):
        return {(k, r["kind"]): r["paired"] for k, rows in score["direct"]["rows"].items() for r in rows}
    a, b = outcomes(one), outcomes(two)
    if set(a) != set(b) or not a:
        raise ValueError("Mismatched order populations")
    passed = {p for p in a if a[p] and b[p]}
    counts = {k: sum(kind == k for _, kind in passed) for k in checks.CONTROLS}
    counts["original_pairs"] = sum(counts[k] for k in checks.ORIGINAL)
    counts["reports_both_names"] = sum(kind == "report" and (key, "reverse") in passed for key, kind in passed)
    counts["all"] = sum(all((key, k) in passed for k in checks.CONTROLS) for key in {p[0] for p in a})
    return dict(counts=counts, passed=sorted("/".join(p) for p in passed))


def fresh(makers, panels, data):
    groups = json.loads(CASES.read_bytes())
    if set(groups) != {"by", "bz"} or any(len(g) != 12 for g in groups.values()):
        raise ValueError("Expected two groups of twelve")
    pools = {arm: {x.tobytes() for x in values[0]} for arm, values in data.items()}
    pools[BASE] = pools["attention"]
    original = run_order(groups, makers, panels, pools)
    for cases in groups.values():
        for case in cases:
            for kind, texts in case["pairs"].items():
                case["pairs"][kind] = [swap(t) for t in texts]
    reverse = run_order(groups, makers, panels, pools)
    stable = {a: paired(original["scores"][a], reverse["scores"][a]) for a in makers}
    return dict(original=original, reverse=reverse, stable=stable)


def run(history):
    earlier = json.loads(previous.HISTORY.read_bytes())
    hashes = dict(earlier["hashes"])
    if any(digest(ROOT/k) != h for k, h in hashes.items()):
        raise ValueError("Prior weights changed")
    with label_trial.systems() as (base, training, _, combined, probe, nets, *_):
        labels = json.loads(label_trial.OUTPUT.read_bytes())
        if base != labels["hashes"] or training != labels["training"]:
            raise ValueError("Prior label readers changed")
        ref = nets["both"][0]
        data = train_amount.arrays(ref.vocab, ref.english)
        audits = {k: z for k, (_, _, z) in data.items()}
        if audits["attention"] != earlier["training"][BASE]:
            raise ValueError("Expected the same full inputs and targets")
        registry = Registry()
        saved, _, _ = previous.source()
        label_binding.register(registry, ROOT, combined["owners"], saved["examples"])
        frozen = registry.bind("owners", 1, name="binding-frozen").load()
        if frozen is None:
            raise ValueError("Missing fallback")
        old.register(registry, ROOT, frozen, earlier["training"])
        new.register(registry, ROOT, frozen, audits)
        makers, panels, configs = {}, {}, {}
        for arm in ARMS:
            key = ("qualifier-" if arm == BASE else "amount-")+arm
            panel = registry.bind("owners", 1, name=key).load()
            if panel is None:
                raise ValueError("Missing "+key)
            panels[arm] = panel.models
            configs[arm] = dict(combined, owners=panel)
            makers[arm] = factory(configs[arm], probe)
            if arm != BASE:
                for seed in new.SEEDS:
                    file = new.path(ROOT, arm, seed)
                    hashes[file.relative_to(ROOT).as_posix()] = digest(file)
        nets = [*frozen.models, *(m for models in panels.values() for m in models)]
        before = [label_trial.fingerprint(m) for m in nets]
        meta = dict(hashes=hashes, previous=digest_lf(previous.HISTORY), training=audits)
        if history:
            result = binding_trial.history(makers, configs["attention"], probe)
            if json.loads(json.dumps(result["scores"][BASE])) != earlier["scores"][BASE]:
                raise ValueError("Old sentence replay changed")
            result["dependent"] = {a: controls(makers[a], panels[a], a) for a in makers}
        else:
            pre = json.loads(HISTORY.read_bytes())
            if any(pre[k] != v for k, v in meta.items()):
                raise ValueError("Changed readers or training")
            seal = digest_lf(CASES)
            result = fresh(makers, panels, data)
            if digest_lf(CASES) != seal:
                raise ValueError("Cases changed during scoring")
            result.update(history=digest_lf(HISTORY), cases=seal)
        if (before != [label_trial.fingerprint(m) for m in nets]
                or any(digest(ROOT/k) != h for k, h in hashes.items())):
            raise ValueError("Changed weights")
        return dict(**meta, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else OUTPUT, args.write)
