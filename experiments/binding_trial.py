"""ADR 0069. Measure what reaches chat with learned roles and permissions."""

import argparse
import json

import torch

import binding_checks
import label_binding as binding
import label_checks
import label_trial as previous
from person_history import Registry, digest, factory, offline, persist, roster_check
from target_checks import changes, score
import target_trial as target
from target_trial import ROOT, digest_lf
from train_bindings import arrays

HISTORY = ROOT/"binding_history.json"
CASES = ROOT/"binding_cases.json"
OUTPUT = ROOT/"binding_trial.json"


def history(makers, tuned, probe):
    earlier = json.loads(target.EARLIER.read_bytes())["earlier"]
    roster = roster_check(tuned, probe, earlier)
    old = json.loads(target.OUTPUT.read_bytes())
    if old["cases"] != digest_lf(target.CASES):
        raise ValueError("Different earlier cases")
    opened = json.loads(previous.CASES.read_bytes())
    tasks, _, _ = label_checks.prepare(opened, True)
    edits = json.loads(target.CASES.read_bytes())
    scores = {}
    for arm, make in makers.items():
        direct = label_checks.paired_chat(make, tasks)
        bk = score(make, edits, fresh=True)
        delta = changes(old["scores"]["unchanged"]["rows"], bk["rows"])
        if arm == "reference":
            last = json.loads(previous.OUTPUT.read_bytes())
            saved = json.loads(previous.HISTORY.read_bytes())["bk"]
            if (json.loads(json.dumps(direct)) != last["scores"]["both"] or
                    json.loads(json.dumps(dict(bk, changes=delta))) != saved):
                raise ValueError("Reference chats changed")
        scores[arm] = dict(direct=direct, edits=bk, changes=delta)
        print(arm, *(direct["counts"][k] for k in ("assert_complete", "contents_complete",
              "quartets", "unsafe", "wrong_answer")), *(bk["counts"][k] for k in (
              "correct_answered", "report_pair", "unauthorized", "complete")), flush=True)
    return dict(roster=roster, scores=scores)


def run(historical):
    prev = json.loads(previous.OUTPUT.read_bytes())
    sources = {p.name: digest_lf(p) for p in (previous.OUTPUT, previous.HISTORY, previous.CASES,
                                                target.OUTPUT, target.EARLIER, target.CASES)}
    if (prev["history"] != digest_lf(previous.HISTORY) or prev["cases"] != digest_lf(previous.CASES)):
        raise ValueError("Reference trial changed")
    with previous.systems() as (previous_hashes, training, create, combined, probe, nets, *_):
        if previous_hashes != prev["hashes"] or training != prev["training"]:
            raise ValueError("Different reference models or data")
        ref = nets["both"][0]
        x, _, signature = arrays(ref.vocab, ref.english)
        hashes = dict(previous_hashes)
        registry = Registry()
        binding.register(registry, ROOT, combined["owners"], signature)
        makers, readers = dict(reference=create["both"]), {}
        for arm in binding.ARMS:
            owner = registry.bind("owners", 1, name="binding-"+arm).load()
            if owner is None:
                raise ValueError("Missing binding readers")
            for seed in binding.SEEDS:
                path = binding.DIRECTORY/f"{arm}-{seed}.pt"
                hashes[path.relative_to(ROOT).as_posix()] = digest(path)
            readers[arm] = owner.models
            config = dict(combined, owners=owner)
            makers[arm] = factory(config, probe)
            if arm == "tuned":
                tuned = config
        models = [m for group in readers.values() for m in group]
        before = [previous.fingerprint(m) for m in models]
        if historical:
            results = history(makers, tuned, probe)
        else:
            pre = json.loads(HISTORY.read_bytes())
            if (pre["sources"] != sources or pre["hashes"] != hashes or pre["examples"] != signature):
                raise ValueError("Changed history or checkpoints")
            results = binding_checks.evaluate(json.loads(CASES.read_bytes()), makers, readers,
                                              {row.tobytes() for row in x})
            results.update(cases=digest_lf(CASES), history=digest_lf(HISTORY))
        if (before != [previous.fingerprint(m) for m in models] or
                any(digest(ROOT/k) != h for k, h in hashes.items())):
            raise AssertionError("Changed model weights")
    return dict(hashes=hashes, sources=sources, examples=signature, **results)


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
