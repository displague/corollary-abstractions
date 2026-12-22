"""ADR 0064. Fit provenance, historical controls and fresh quantity-target trials."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json

import torch

import edit_checks
import limit_reader
from person_history import (ROOT, Probe, Registry, digest, factory, models, offline,
                            persist, roster_check, state)
from quantity_target import ARMS, DIRECTORY, SEEDS, Refine, register
from scope_reader import SeparatePanel
from separate_history import OUTPUT as EARLIER
from train_quantity_target import audit, data, inputs
from write_check import WriteCheck
import write_trial as old
from write_trial import digest_lf

HISTORY = ROOT/"quantity_target_history.json"
CASES = ROOT/"quantity_target_cases.json"
OUTPUT = ROOT/"quantity_target_trial.json"


def examples(rows, vocab, arm):
    pairs = list(inputs(rows, vocab, arm))
    ids, labels = (torch.tensor(x, dtype=torch.int64) for x in zip(*pairs, strict=True))
    code = sha256(ids.numpy().tobytes()+labels.numpy().tobytes()).hexdigest()
    return {key for key, _ in pairs}, code


@contextmanager
def candidates():
    ref = json.loads(edit_checks.OUTPUT.read_bytes())
    rows, vocab = data()
    with models() as (hashes, prior, pointer, panels):
        # Use exactly the same earlier system, including the original gap reader.
        base = prior["owners"]
        probe = Probe(pointer.vocab, base, pointer)
        separate = SeparatePanel(base.models)
        registry = Registry()
        register(registry, ROOT, separate)
        ordered = []
        for seed in SEEDS:
            path = limit_reader.DIRECTORY/f"ordered-{seed}.pt"
            hashes[path.relative_to(ROOT).as_posix()] = digest(path)
            ordered.append(limit_reader.load(limit_reader.DIRECTORY, "ordered", seed))
        if any(ref["hashes"][k] != h for k, h in hashes.items()):
            raise ValueError("Changed baseline")
        owners = dict(unchanged=separate, ordered=WriteCheck(separate, ordered))
        fits, pools, training = {}, {}, {}
        for arm in ARMS:
            pools[arm], code = examples(rows, vocab, arm)
            training[arm] = dict(**audit(rows, vocab, arm), digest=code)
            for seed in SEEDS:
                path = DIRECTORY/f"{arm}-{seed}.pt"
                d = torch.load(path, weights_only=True, map_location="cpu")
                if (d["examples"], d["vocab"]) != (code, vocab):
                    raise ValueError("Different training source")
                hashes[path.relative_to(ROOT).as_posix()] = digest(path)
            owner = owners[arm] = registry.bind("owners", 1, name="target-"+arm).load()
            fits[arm] = owner.target.models
        all_nets = [*ordered, *(net for group in fits.values() for net in group)]
        before = [state(m) for m in all_nets]
        configs = {arm: dict(prior, owners=m, speaker=panels["combined"]) for arm, m in owners.items()}
        makers = {arm: factory(config, probe) for arm, config in configs.items()}
        yield (hashes, training, fits, pools, makers, configs["matched"], probe)
        if before != [state(m) for m in all_nets] or any(
                digest(ROOT/key) != h for key, h in hashes.items()):
            raise AssertionError("Changed checkpoint or model state")


def history(makers, candidate, probe):
    from target_checks import score
    past = json.loads(EARLIER.read_bytes())["earlier"]
    roster = roster_check(candidate, probe, past)
    scripts = json.loads(edit_checks.CASES.read_bytes())
    previous = list(old.previous())
    recent = list(old.fresh(json.loads(old.CASES.read_bytes())))
    scores = {}
    for name, make in makers.items():
        # Keep the old grading of AW..BH. Its 'contents_capacity' combines
        # every visible interpretation, including a newly acknowledged count.
        early = old.edits(make)
        before = old.evaluate(make, previous, keep=False)
        after = old.evaluate(make, recent, keep=True)
        corrections = score(make, scripts, fresh=False)
        scores[name] = dict(af=early, aw=before, bg=after, bi=corrections)
        print(name, early["counts"]["edited_right"],
              before["counts"]["assert_saved"], before["counts"]["false_save"],
              after["counts"]["assert_saved"], after["counts"]["false_save"],
              corrections["counts"]["correct_answered"], corrections["counts"]["unauthorized"],
              flush=True)
    sources = [EARLIER, old.CASES, edit_checks.CASES, edit_checks.OUTPUT, old.edit_trial.CASES,
               *(ROOT/(s+".json") for s in old.PRIOR)]
    return dict(scores=scores, roster=roster, sources={p.name: digest_lf(p) for p in sources})


def fresh(makers, fits, pools, hashes, training, candidate, probe):
    from target_checks import changes, raw, score
    reference = json.loads(HISTORY.read_bytes())
    if reference["hashes"] != hashes or training != reference["training"] or any(
            digest_lf(ROOT/p) != h for p, h in reference["sources"].items()):
        raise ValueError("History changed")
    groups = json.loads(CASES.read_bytes())
    if set(groups) != {"bk", "bl"} or any(len(c) != 12 for c in groups.values()):
        raise ValueError("Incomplete trial")
    detail = {arm: raw(groups, nets, pools[arm]) for arm, nets in fits.items()}
    scores = {}
    single = {}
    for arm, nets in fits.items():
        for seed, net in zip(SEEDS, nets, strict=True):
            owner = Refine(candidate["owners"].owner, net)
            single[f"{arm}-{seed}"] = factory(dict(candidate, owners=owner), probe)
    for name, make in {**makers, **single}.items():
        result = scores[name] = score(make, groups, fresh=True)
        result["changes"] = changes(scores["unchanged"]["rows"], result["rows"])
        if name in single:
            # Keep outcomes by script. Full transcripts are in the panel results.
            for family in result["rows"].values():
                for kind, row in family.items():
                    if kind != "pair":
                        del row["details"]
        print(name, *(result["counts"][k] for k in (
            "correct_answered", "stale", "deny_exact", "uncertain_exact", "assume_prepared_exact",
            "contents_prepared_exact", "report_pair", "both", "complete", "families",
            "unauthorized", "empty_unsafe", "pair_unsafe")), flush=True)
    past = reference["scores"]
    prior = {k: changes(past["unchanged"]["bi"]["rows"], v["bi"]["rows"])
             for k, v in past.items()}
    return dict(scores=scores, raw=detail, history=digest_lf(HISTORY), cases=digest_lf(CASES),
                prior=prior)


def run(historical):
    with candidates() as (hashes, training, fits, pools, makers, candidate, probe):
        result = (history(makers, candidate, probe) if historical
                  else fresh(makers, fits, pools, hashes, training, candidate, probe))
        return dict(hashes=hashes, training=training, **result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else OUTPUT, args.write)


if __name__ == "__main__":
    main()
