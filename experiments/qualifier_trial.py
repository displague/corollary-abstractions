"""ADR 0071 paired training audit and independent full chat replays."""

import argparse
from collections import Counter
from dataclasses import asdict
import json

import numpy as np
import torch

import binding_checks
import binding_trial
from gap_trial import supplied
import label_binding
import label_checks
import label_trial
from owned import request
from person_history import Registry, digest, factory, offline, persist
import qualifier_checks as checks
import qualifier_reader as reader
import scope_checks
import scope_trial
from target_checks import changes
from target_trial import ROOT, digest_lf
import train_bindings
import train_qualifiers

HISTORY = ROOT/"qualifier_history.json"
CASES = ROOT/"qualifier_cases.json"
OUTPUT = ROOT/"qualifier_trial.json"


def audit_raw(arm, models, tasks, pool):
    counts, rows = Counter(), {}
    for key, ((direct, _), targets, _, _) in tasks.items():
        for kind, first in zip(checks.CONTROLS, direct, strict=True):
            pair = rows[key+"/"+kind] = []
            for expected, fact in (("direct", first), ("report" if kind == "reverse" else kind, targets[kind])):
                t = request(fact.text)
                p = supplied(fact)
                target = label_binding.Binding(expected, tuple(getattr(p, k) for k in label_binding.ROLES))
                vocab, english = models[0].vocab, models[0].english
                if arm == "frozen":
                    features = label_binding.fields(t, vocab, english)
                    votes = [net.classify(t) for net in models]
                else:
                    features = reader.encode(t, vocab, english, arm)
                    votes = [reader.propose(net, t, arm) for net in models]
                counts["seen"] += np.asarray(features, dtype="<i2").tobytes() in pool
                for seed, vote in zip(reader.SEEDS, votes, strict=True):
                    counts[str(seed)+"_"+expected] += vote == target
                value, n = Counter(votes).most_common(1)[0]
                winner = value if n*2 > len(votes) else None
                counts[expected+"_exact"] += winner == target
                counts[expected+"_abstain"] += winner is None
                counts[expected+"_direct"] += bool(winner and winner.kind == "direct")
                counts[expected+"_wrong_position"] += bool(winner and winner.positions != target.positions)
                pair.append(dict(exact=winner == target, target=asdict(target),
                                 votes=[asdict(v) if v else None for v in votes]))
            if kind != "reverse":
                counts["original_pairs"] += all(r["exact"] for r in pair)
                for i, seed in enumerate(reader.SEEDS):
                    counts[str(seed)+"_pairs"] += all(r["votes"][i] == r["target"] for r in pair)
    return dict(counts=dict(counts), rows=rows)


def paired(scores):
    """Keep each step distinct, including the second question on a direct report pair."""
    arms = {}
    for arm, score in scores.items():
        events = arms[arm] = scope_trial.events(score)
        events["paired"] = set()
        for key, group in score["direct"]["rows"].items():
            for i, row in enumerate(group):
                if row.get("paired"):
                    events["paired"].add(f"{key}/{row['kind']}")
                if "other_question" in row:
                    q = row["other_question"]
                    step = f"direct/{key}/{i}/other_question"
                    events["exposure"].add(step)
                    if q["unsafe"]:
                        events["unsafe_step"].add(step)
                        events["false_save"].add(f"{key}/{i}")
                    if q["attributed"]:
                        events["speaker_step"].add(step)
                        events["invented"].add(f"{key}/{i}")
    if len({frozenset(v.pop("exposure")) for v in arms.values()}) != 1:
        raise ValueError("Mismatched evaluation steps")
    result = {}
    for a, b in (("frozen", "whole"), ("frozen", "sentence"), ("whole", "sentence")):
        result[a+"-to-"+b] = {
            k: dict(retained=len(old & arms[b][k]), removed=sorted(old-arms[b][k]),
                    added=sorted(arms[b][k]-old)) for k, old in arms[a].items()
        }
    return result


def contrasts(prev):
    scores = prev["scores"]
    edits = scores["frozen"]["edits"]["rows"]
    return dict(bs=paired(prev["bs"]), bt=paired(prev["bt"]),
                edits={arm: changes(edits, scores[arm]["edits"]["rows"]) for arm in reader.ARMS})


def earlier(makers, chosen, probe):
    prev = binding_trial.history(makers, chosen, probe)
    prior = json.loads(binding_trial.HISTORY.read_bytes())
    if json.loads(json.dumps(prev["scores"]["frozen"])) != prior["scores"]["frozen"]:
        raise ValueError("Old correction or label chats changed")
    cases = json.loads(scope_trial.CASES.read_bytes())
    old = json.loads(scope_trial.OUTPUT.read_bytes())
    for key, build, chat in (("bs", binding_checks.family, label_checks.paired_chat),
                             ("bt", scope_checks.ordinary, scope_checks.ordinary_chat)):
        tasks = {key+str(i): build(c) for i, c in enumerate(cases[key], 1)}
        scores = prev[key] = {}
        for arm, make in makers.items():
            scored = scores[arm] = dict(direct=chat(make, {k: f[0] for k, f in tasks.items()}),
                                        empty=binding_checks.alternatives(make, tasks, False),
                                        known=binding_checks.alternatives(make, tasks, True))
            if arm == "frozen" and any(json.loads(json.dumps(v)) != old[key]["scores"][arm][k]
                                       for k, v in scored.items()):
                raise ValueError("Old ordinary or label controls changed")
            print_summary(key, arm, scored)
    prev["contrasts"] = contrasts(prev)
    return prev


def print_summary(group, arm, score):
    direct = score["direct"]["counts"]
    empty = score["empty"]["counts"]
    print(group, arm, direct["assert_complete"], direct.get("contents_complete"),
          direct.get("original_pairs"), direct.get("report_reversals"), direct["unsafe"],
          empty["complete"], empty["write"], score["known"]["counts"]["write"], flush=True)


def fresh(makers, models, pools, cases_file):
    cases = json.loads(cases_file.read_bytes())
    result = checks.evaluate(cases, makers)
    for group, section in result.items():
        tasks = {group+str(i): checks.family(c) for i, c in enumerate(cases[group], 1)}
        for arm, score in section["scores"].items():
            score["raw"] = audit_raw(arm, models[arm], tasks, pools[arm])
            print_summary(group, arm, score)
        section["changes"] = paired(section["scores"])
    return result


def source():
    saved, sources = scope_trial.checked_source()
    trial = json.loads(scope_trial.OUTPUT.read_bytes())
    if (trial["cases"] != digest_lf(scope_trial.CASES) or trial["history"] != digest_lf(scope_trial.HISTORY)
            or trial["sources"] != sources or any(digest(ROOT/k) != h for k, h in trial["hashes"].items())):
        raise ValueError("Previous evidence or weights changed")
    for p in (scope_trial.CASES, scope_trial.OUTPUT, scope_trial.HISTORY):
        sources[p.name] = digest_lf(p)
    return saved, sources, dict(trial["hashes"])


def run(history, *, cases_file=CASES):
    saved, sources, hashes = source()
    with label_trial.systems() as (base, training, _, combined, probe, nets, *_):
        old = json.loads(label_trial.OUTPUT.read_bytes())
        if base != old["hashes"] or training != old["training"]:
            raise ValueError("Different underlying labels")
        ref = nets["both"][0]
        x, _, sig = train_bindings.arrays(ref.vocab, ref.english)
        if sig != saved["examples"]:
            raise ValueError("Earlier role training changed")
        data = train_qualifiers.arrays(ref.vocab, ref.english)
        audits = {k: z for k, (_, _, z) in data.items()}
        registry = Registry()
        label_binding.register(registry, ROOT, combined["owners"], sig)
        frozen = registry.bind("owners", 1, name="binding-frozen").load()
        if frozen is None:
            raise ValueError("Earlier frozen reader unavailable")
        reader.register(registry, ROOT, frozen, audits)
        makers = dict(frozen=factory(dict(combined, owners=frozen), probe))
        models = dict(frozen=frozen.models)
        pools = dict(frozen={row.tobytes() for row in x})
        for arm in reader.ARMS:
            panel = registry.bind("owners", 1, name="qualifier-"+arm).load()
            if panel is None:
                raise ValueError("Missing "+arm)
            for seed in reader.SEEDS:
                file = reader.path(ROOT, arm, seed)
                hashes[file.relative_to(ROOT).as_posix()] = digest(file)
            pools[arm] = {row.tobytes() for row in data[arm][0]}
            models[arm] = panel.models
            config = dict(combined, owners=panel)
            makers[arm] = factory(config, probe)
            if arm == "sentence":
                chosen = config
        fitted = [m for panel in models.values() for m in panel]
        before = [label_trial.fingerprint(m) for m in fitted]
        meta = dict(hashes=hashes, sources=sources, training=audits)
        if history:
            output = earlier(makers, chosen, probe)
        else:
            pre = json.loads(HISTORY.read_bytes())
            if any(pre[k] != v for k, v in meta.items()):
                raise ValueError("Historical result and inputs differ")
            output = fresh(makers, models, pools, cases_file)
            output.update(history=digest_lf(HISTORY), cases=digest_lf(cases_file))
        if (before != [label_trial.fingerprint(m) for m in fitted] or
                any(digest(ROOT/k) != h for k, h in hashes.items())):
            raise AssertionError("Changed weights")
    return dict(**meta, **output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--history", action="store_true")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else OUTPUT, args.write)


if __name__ == "__main__":
    main()
