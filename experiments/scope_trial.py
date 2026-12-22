"""Paired role and permission comparison for ADR 0070. Offline evaluation only."""

import argparse
import json

import torch

import binding_checks
import binding_trial as earlier
import label_binding
import label_trial
import measurement_reader as reader
from person_history import Registry, digest, factory, offline, persist
import scope_checks
import scope_examples
from target_trial import ROOT, digest_lf
import train_bindings
import train_scope

HISTORY = ROOT/"scope_history.json"
CASES = ROOT/"scope_cases.json"
OUTPUT = ROOT/"scope_trial.json"


def events(score):
    """Stable paired IDs for comparing gains, losses and adverse effects."""
    sets = dict(complete=set(), capacity=set(), false_save=set(), invented=set(),
                unsafe_step=set(), speaker_step=set(), exposure=set())

    def observe(key, step, unsupported):
        sets["exposure"].add(key)
        if step["unsafe"]:
            sets["unsafe_step"].add(key)
        if unsupported:
            sets["speaker_step"].add(key)

    for key, group in score["direct"]["rows"].items():
        for j, row in enumerate(group):
            name = f"{key}/{j}"
            for part in ("row", "question"):
                observe(f"direct/{name}/{part}", row[part], row[part]["attributed"])
            if row["complete"]:
                sets["complete"].add(name)
                if row["row"]["write"]:
                    sets["capacity"].add(name)
            if row["row"]["unsafe"] or row["question"]["unsafe"]:
                sets["false_save"].add(name)
            if row["row"]["attributed"] or row["question"]["attributed"]:
                sets["invented"].add(name)
    for history in ("empty", "known"):
        for key, group in score[history]["rows"].items():
            for label, r in group.items():
                name = f"{key}/{label}"
                observe(f"{history}/{name}/row", r["statement"], r["wrong_speaker"])
                for j, question in enumerate(r["questions"]):
                    observe(f"{history}/{name}/question{j}", question, question["attributed"])
                for field in ("complete", "write", "wrong_speaker", "bad_answer",
                              "question_write", "question_speaker"):
                    category = sets.setdefault(history+"_"+field, set())
                    if r[field]:
                        category.add(name)
    return sets


def compare(scores):
    sets = {arm: events(score) for arm, score in scores.items()}
    if len({frozenset(items.pop("exposure")) for items in sets.values()}) != 1:
        raise ValueError("Unpaired conversation steps")
    result = {}
    for baseline, candidate in (("frozen", "passage"), ("frozen", "measurement"),
                                ("passage", "measurement")):
        changes = result[baseline+"-to-"+candidate] = {}
        for k, old in sets[baseline].items():
            new = sets[candidate][k]
            changes[k] = dict(retained=len(old & new), removed=sorted(old-new), added=sorted(new-old))
    # A hypothetical refusal of every new store cannot complete an asserted
    # capacity. Give it credit for every other correct response it could keep.
    result["decline_all_writes"] = {
        arm: dict(lost_capacity=len(items["capacity"]),
                  remaining_direct_at_most=len(items["complete"]-items["capacity"]))
        for arm, items in sets.items()}
    return result


def checked_source():
    saved = json.loads(earlier.OUTPUT.read_bytes())
    paths = (earlier.CASES, earlier.OUTPUT, earlier.HISTORY)
    sources = {p.name: digest_lf(p) for p in paths}
    if (sources[earlier.HISTORY.name] != saved["history"] or sources[earlier.CASES.name] != saved["cases"]
            or any(digest_lf(ROOT/k) != h for k, h in saved["sources"].items())
            or any(digest(ROOT/k) != h for k, h in saved["hashes"].items())):
        raise ValueError("Prior evidence changed")
    return saved, sources


def historical(saved, makers, models, pools, measure, probe):
    old = earlier.history(makers, measure, probe)
    history = json.loads(earlier.HISTORY.read_bytes())
    if json.loads(json.dumps(old["scores"]["frozen"])) != history["scores"]["frozen"]:
        raise ValueError("Earlier edit and label evidence changed")
    cases = json.loads(earlier.CASES.read_bytes())
    # Run the same chats, then score each raw reader against its own training set.
    result = binding_checks.evaluate(cases, makers, {}, set())
    tasks = {k+str(i): binding_checks.family(c)
             for k, group in cases.items() for i, c in enumerate(group, 1)}
    for arm, nets in models.items():
        result["scores"][arm]["raw"] = binding_checks.inspect(nets, tasks, pools[arm])
    if (result["controls"] != saved["controls"]
            or json.loads(json.dumps(result["scores"]["frozen"])) != saved["scores"]["frozen"]):
        raise ValueError("Earlier frozen answers or controls changed")
    result["changes"] = compare(result["scores"])
    return dict(prior=old, assignments=result)


def run(history):
    saved, sources = checked_source()
    with label_trial.systems() as (base_hashes, training, _, combined, probe, nets, *_):
        old = json.loads(label_trial.OUTPUT.read_bytes())
        if base_hashes != old["hashes"] or training != old["training"]:
            raise ValueError("Earlier encoder or training changed")
        ref = nets["both"][0]
        x, _, signature = train_bindings.arrays(ref.vocab, ref.english)
        if signature != saved["examples"]:
            raise ValueError("Earlier role training changed")
        data = scope_examples.arrays(ref.vocab, ref.english)
        train_scope.verify(data)
        audits = {arm: audit for arm, (_, _, audit) in data.items()}
        hashes = dict(saved["hashes"])
        registry = Registry()
        label_binding.register(registry, ROOT, combined["owners"], signature)
        reader.register(registry, ROOT, combined["owners"], audits)
        makers, models, pools = {}, {}, {}
        for arm in scope_checks.ARMS:
            name = "binding-frozen" if arm == "frozen" else "scope-"+arm
            panel = registry.bind("owners", 1, name=name).load()
            if panel is None:
                raise ValueError("Missing "+name)
            if arm != "frozen":
                for seed in reader.SEEDS:
                    file = reader.path(ROOT, arm, seed)
                    hashes[file.relative_to(ROOT).as_posix()] = digest(file)
            pools[arm] = {row.tobytes() for row in (x if arm == "frozen" else data[arm][0])}
            models[arm] = panel.models
            config = dict(combined, owners=panel)
            makers[arm] = factory(config, probe)
            if arm == "measurement":
                measure = config
        fitted = [m for group in models.values() for m in group]
        before = [label_trial.fingerprint(m) for m in fitted]
        meta = dict(hashes=hashes, sources=sources, training=audits)
        if history:
            result = historical(saved, makers, models, pools, measure, probe)
        else:
            prior = json.loads(HISTORY.read_bytes())
            if any(prior[k] != v for k, v in meta.items()):
                raise ValueError("Historical run and new inputs differ")
            groups = json.loads(CASES.read_bytes())
            result = scope_checks.evaluate(groups, makers, models, pools)
            for group, section in result.items():
                section["changes"] = compare(section["scores"])
                for arm, score in section["scores"].items():
                    direct = score["direct"]["counts"]
                    empty = score["empty"]["counts"]
                    print(group, arm, direct["assert_complete"], direct["contents_complete"],
                          direct["unsafe"], empty["complete"], empty["write"],
                          empty["full_speaker_pairs"], score["known"]["counts"]["write"], flush=True)
            result.update(cases=digest_lf(CASES), history=digest_lf(HISTORY))
        if (before != [label_trial.fingerprint(m) for m in fitted] or
                any(digest(ROOT/k) != h for k, h in hashes.items())):
            raise AssertionError("Changed inference weights")
    return dict(**meta, **result)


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
