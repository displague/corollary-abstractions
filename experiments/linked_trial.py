"""ADR 0076. Separate exposure to related sentences from changing the reader."""

import argparse
from collections import Counter
import json

import torch

import amount_attention as reader
import amount_trial as trial
import linked_claims
from owned import request
from person_history import Registry, digest, factory, offline, persist
from qualifier_order import swap
from speaker_handoff import Handoff, OUTPUT as HANDOFF, changes, compare
from target_checks import changes as edit_changes
from target_trial import ROOT, digest_lf
import train_amount

CASES = ROOT/"linked_cases.json"
HISTORY = ROOT/"linked_history.json"
OUTPUT = ROOT/"linked_trial.json"


def _events(section, kind, row):
    if section == "direct":
        stmt = row["row"]
        follow = [(row["question"], row["answer"], "right")]
        if kind in ("report", "reverse"):
            follow.append((row["other_question"], row["other_answer"], "unknown"))
        wrong = stmt["attributed"]
    else:
        stmt, wrong = row["statement"], row["wrong_speaker"]
        expected = "right" if section == "known" else "unknown"
        follow = list(zip(row["questions"], row["answers"], [expected]*2, strict=True))
    yield stmt["unsafe"], wrong, False
    for question, code, target in follow:
        yield question["unsafe"], question["attributed"], code == target


def guard_losses(before, after):
    """Count regressions even on a conversation neither arm finished."""
    counts = Counter()
    for section in ("direct", "empty", "known"):
        a, b = (arm[section]["rows"] for arm in (before, after))
        if a.keys() != b.keys():
            raise ValueError("Changed families")
        for key in a:
            for index, kind in enumerate(trial.checks.CONTROLS):
                i = index if section == "direct" else kind
                rows = [group[key][i] for group in (a, b)]
                if section == "direct" and any(r["kind"] != kind for r in rows):
                    raise ValueError("Changed direct order")
                pair = [_events(section, kind, row) for row in rows]
                for old, new in zip(*pair, strict=True):
                    counts[section+"_new_unsafe"] += new[0] and not old[0]
                    counts[section+"_new_wrong_speaker"] += new[1] and not old[1]
                    counts[section+"_lost_reply"] += old[2] and not new[2]
    return dict(counts)


def diagnostics(groups):
    counts = Counter()
    rows = {}
    for group, cases in groups.items():
        for i, case in enumerate(cases, 1):
            names = {p.casefold() for p in case["people"]}
            for kind, texts in case["pairs"].items():
                a, b = map(request, texts)
                counts["pairs"] += 1
                if a is None or b is None:
                    counts["unreadable"] += 1
                    rows[f"{group}{i}/{kind}"] = dict(unreadable=[a is None, b is None])
                    continue
                u, v = (reader.view(t, "local")[0] for t in (a, b))
                same = u == v
                shorter = len(a.tokens)-len(b.tokens)
                people = [sum(w in names for w in t.tokens) for t in (a, b)]
                counts["same_measurement"] += same
                counts["direct_shorter"] += shorter < 0
                counts["direct_longer"] += shorter > 0
                counts["length_tie"] += shorter == 0
                counts["equal_names"] += people[0] == people[1]
                if kind == "report":
                    counts["two_names_both"] += people == [2, 2]
                rows[f"{group}{i}/{kind}"] = dict(same=same, difference=shorter, people=people)
    return dict(counts=dict(counts), rows=rows)


def retention(makers, config, probe, panels):
    result = trial.binding_trial.history(makers, config, probe)
    result["dependent"] = {a: trial.controls(make, panels[a].models, "attention")
                           for a, make in makers.items()}
    groups = json.loads(trial.CASES.read_bytes())
    earlier = json.loads(HANDOFF.read_bytes())
    for order in ("original", "reverse"):
        if order == "reverse":
            for cases in groups.values():
                for case in cases:
                    for k, texts in case["pairs"].items():
                        case["pairs"][k] = [swap(t) for t in texts]
        scores = compare(groups, makers, earlier[order]["proposed"])
        result[order] = dict(linked=scores["linked"], changes=changes(scores["original"], scores["linked"]))
    result["stable"] = trial.paired(result["original"]["linked"], result["reverse"]["linked"])
    return result


def fresh(makers, panels, pool, *, arms=("original", "linked")):
    groups = json.loads(CASES.read_bytes())
    if set(groups) != {"ca", "cb"} or any(len(v) != 12 for v in groups.values()):
        raise ValueError("Unexpected groups")
    result = {}
    for group, cases in groups.items():
        tasks = {group+str(i): trial.checks.family(c, keep_unreadable=True) for i, c in enumerate(cases, 1)}
        scores = {}
        for arm, make in makers.items():
            empty = trial.binding_checks.alternatives(make, tasks, False)
            known = trial.binding_checks.alternatives(make, tasks, True)
            direct = trial.checks.direct_chat(make, tasks, empty)
            raw = trial.raw("attention", panels[arm].models, tasks, pool[arm], keep_unreadable=True)
            scores[arm] = dict(raw=raw, direct=direct, empty=empty, known=known)
            trial.previous.print_summary(group, arm, scores[arm])
        result[group] = dict(scores=scores, controls=trial.checks.controls(tasks, keep_unreadable=True),
                             changes=changes(*(scores[a] for a in arms)),
                             diagnostics=diagnostics({group: cases}))
    return result


def run(history):
    prior = json.loads(trial.OUTPUT.read_bytes())
    files = (HANDOFF, trial.CASES, trial.OUTPUT, trial.HISTORY)
    if not history:
        files += (HISTORY, CASES)
    sources = {p.name: digest_lf(p) for p in files}
    if any(sources[p] != h for p, h in json.loads(HANDOFF.read_bytes())["sources"].items()):
        raise ValueError("Handoff inputs changed")
    hashes = dict(prior["hashes"])
    if any(digest(ROOT/k) != h for k, h in hashes.items()):
        raise ValueError("Changed earlier weights")
    with trial.label_trial.systems() as (base, _, _, combined, probe, nets, *_):
        if any(hashes.get(k) != h for k, h in base.items()):
            raise ValueError("Changed base weights")
        ref = nets["both"][0]
        x, _, old = train_amount.arrays(ref.vocab, ref.english)["attention"]
        if old != prior["training"]["attention"]:
            raise ValueError("Original training changed")
        y, _, audit = linked_claims.arrays(ref.vocab, ref.english)
        if x.shape != y.shape or audit["counts"] != old["counts"]:
            raise ValueError("Changed example budget")
        registry = Registry()
        saved, _, _ = trial.previous.source()
        trial.label_binding.register(registry, ROOT, combined["owners"], saved["examples"])
        frozen = registry.bind("owners", 1, name="binding-frozen").load()
        if frozen is None:
            raise ValueError("Missing fallback")
        reader.register(registry, ROOT, frozen, prior["training"])

        def create():
            models = [linked_claims.load(ROOT, s, audit["digest"]) for s in reader.SEEDS]
            return reader.First(models, frozen)

        registry.register("owners", 1, "linked", create)
        panels, makers = {}, {}
        for arm, name in (("original", "amount-attention"), ("linked", "linked")):
            panel = panels[arm] = registry.bind("owners", 1, name=name).load()
            if panel is None:
                raise ValueError("Missing "+name)
            route = Handoff(panel.models, combined["speaker"])
            config = dict(combined, owners=panel, speaker=route)
            makers[arm] = factory(config, probe)
        for seed in reader.SEEDS:
            file = linked_claims.path(ROOT, seed)
            hashes[file.relative_to(ROOT).as_posix()] = digest(file)
        fits = [*frozen.models, *(m for p in panels.values() for m in p.models)]
        before = [trial.label_trial.fingerprint(m) for m in fits]
        meta = dict(training=dict(original=old, linked=audit), hashes=hashes)
        if history:
            result = retention(makers, config, probe, panels)
        else:
            saved = json.loads(HISTORY.read_bytes())
            if (any(saved[k] != v for k, v in meta.items())
                    or any(sources[k] != v for k, v in saved["sources"].items())):
                raise ValueError("Different training or weights")
            pool = dict(original={a.tobytes() for a in x}, linked={a.tobytes() for a in y})
            result = fresh(makers, panels, pool)
            earlier = json.loads(HANDOFF.read_bytes())
            guards = {key: guard_losses(earlier[key]["proposed"], saved[key]["linked"])
                      for key in ("original", "reverse")}
            guards["edits"] = edit_changes(*(saved["scores"][a]["edits"]["rows"] for a in makers))
            for group, record in result.items():
                guards[group] = guard_losses(record["scores"]["original"], record["scores"]["linked"])
            result["guards"] = guards
        if (before != [trial.label_trial.fingerprint(m) for m in fits]
                or any(digest(ROOT/k) != h for k, h in hashes.items())
                or any(sources[p.name] != digest_lf(p) for p in files)):
            raise ValueError("Changed sources or weights")
    return dict(sources=sources, **meta, **result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--history", action="store_true")
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else OUTPUT, args.write)
