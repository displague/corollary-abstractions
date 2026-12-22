"""ADR 0067. Replay older chats and then the frozen blind test without generation or fitting."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json

import torch

import edit_checks
import label_checks as checks
import label_reader as reader
from person_history import Registry, digest, factory, offline, persist, roster_check, state
import quantity_positions as position
import target_checks
import target_trial as target
from target_trial import ROOT, digest_lf
from train_labels import audit, codes, data
import write_trial as old

HISTORY = ROOT/"repeated_label_history.json"
CASES = ROOT/"repeated_label_cases.json"
OUTPUT = ROOT/"repeated_label_trial.json"


def fingerprint(m):
    return state(m), sha256(m.external.numpy().tobytes()).hexdigest()


@contextmanager
def systems():
    previous = json.loads(target.OUTPUT.read_bytes())
    with target.candidates() as (hashes, training, prior, previous_pools, makers, config, probe):
        if hashes != previous["hashes"] or training != previous["training"]:
            raise ValueError("Changed reference")
        rows, vocab = data()
        if prior["matched"][0].vocab != vocab:
            raise ValueError("Changed original lexical IDs")
        words = {token for tokens, _ in rows for token in tokens}
        registry = Registry()
        english, _, _ = reader.replay(ROOT, "both", reader.SEEDS[0])
        fits, pools, audit_rows, expected = {}, {}, {}, {}
        for arm in reader.ARMS:
            x, y, expected[arm] = codes(rows, vocab, arm, english)
            audit_rows[arm] = dict(digest=expected[arm], **audit(x, y))
            pools[arm] = {r.tobytes() for r in x}
        reader.register(registry, ROOT, config["owners"].owner, expected=expected, vocabulary=vocab)
        create = {k: makers[k] for k in ("unchanged", "matched")}
        for arm in reader.ARMS:
            owner = registry.bind("owners", 1, name="label-"+arm).load()
            if owner is None:
                raise ValueError("Missing label reader")
            fits[arm] = owner.target.models
            for seed, net in zip(reader.SEEDS, fits[arm], strict=True):
                path = reader.DIRECTORY/f"{arm}-{seed}.pt"
                hashes[path.relative_to(ROOT).as_posix()] = digest(path)
                if arm in reader.LEXICAL:
                    # A distinct English ID must also distinguish its actual vector.
                    table = net.external
                    if (net.english != english or torch.unique(table, dim=0).shape[0] != len(table)
                            or torch.count_nonzero(table[0])):
                        raise ValueError("English IDs do not identify distinct fixed vectors")
                elif net.english or torch.count_nonzero(net.external):
                    raise ValueError("English signal present in a lexical control")
            current = dict(config, owners=owner)
            create[arm] = factory(current, probe)
            if arm == "both":
                combined = current
        nets = [m for group in fits.values() for m in group]
        before = [fingerprint(m) for m in nets]
        yield (hashes, audit_rows, create, combined, probe, fits, pools, words,
               prior["matched"], previous_pools["matched"])
        if before != [fingerprint(m) for m in nets]:
            raise AssertionError("Inference changed a reader or external features")


def measure(groups, fresh, create, fits, pools, words, earlier, earlier_pool):
    tasks, turns, order = checks.prepare(groups, fresh)
    subsets = checks.slices(turns, order)
    controls = checks.controls(turns)
    if fresh:
        controls["granted"] = checks.granted(groups, turns)
    print("shortcuts", controls, flush=True)
    raw = {arm: checks.raw(turns, nets, pools[arm], subsets) for arm, nets in fits.items()}
    for arm, result in raw.items():
        stats = result["groups"]["all"]
        print(arm, stats["bound"]["best"], stats["stats"]["panel"], flush=True)
    original = position.classify(turns, earlier, earlier_pool)
    scores = {}
    for arm, make in create.items():
        scores[arm] = checks.paired_chat(make, tasks)
        counts = scores[arm]["counts"]
        print(arm, *(counts[k] for k in ("assert_complete", "contents_complete", "quartets",
                                         "unsafe", "unsupported_speaker", "wrong_answer")), flush=True)
    overlap = {}
    if fresh:
        net = fits["both"][0]
        for key, cases in groups.items():
            tags = [t for c in cases for t in c["tags"]]
            overlap[key] = dict(tags=len(tags), distinct=len(set(tags)),
                                trained=sum(t in words for t in tags),
                                lexical=sum(t in net.vocab for t in tags),
                                archived=sum(t in net.english for t in tags),
                                objects=sum(c["name"] in words for c in cases))
    return dict(controls=controls, raw=raw, order=order, scores=scores, matched=original, overlap=overlap)


def history(create, combined, probe):
    ref = json.loads(target.OUTPUT.read_bytes())
    past = json.loads(target.HISTORY.read_bytes())
    fixed = json.loads(position.OUTPUT.read_bytes())
    if (digest_lf(target.CASES) != ref["cases"] or digest_lf(target.HISTORY) != ref["history"]
            or digest_lf(position.CASES) != fixed["cases"] or digest_lf(target.OUTPUT) != fixed["previous"]
            or any(digest_lf(ROOT/k) != h for k, h in past["sources"].items())):
        raise ValueError("Different historical sources")
    roster = roster_check(combined, probe, json.loads(target.EARLIER.read_bytes())["earlier"])
    make = create["both"]
    af = old.edits(make)
    results = {}
    for name, cases, before in (("bi", edit_checks.CASES, past["scores"]["unchanged"]["bi"]),
                                ("bk", target.CASES, ref["scores"]["unchanged"])):
        scored = target_checks.score(make, json.loads(cases.read_bytes()), fresh=name == "bk")
        scored["changes"] = target_checks.changes(before["rows"], scored["rows"])
        results[name] = scored
        print(name, scored["changes"], flush=True)
    return dict(roster=roster, af=af, **results)


def run(historical):
    sources = {p.name: digest_lf(p) for p in (target.OUTPUT, position.OUTPUT, position.CASES)}
    with systems() as (hashes, audit_rows, create, combined, probe, fits, pools, words, earlier, pool):
        if historical:
            extra = history(create, combined, probe)
            groups = json.loads(position.CASES.read_bytes())
        else:
            ref = json.loads(HISTORY.read_bytes())
            if (ref["hashes"] != hashes or ref["training"] != audit_rows
                    or ref["sources"] != sources):
                raise ValueError("Historical run changed")
            groups = json.loads(CASES.read_bytes())
            extra = dict(history=digest_lf(HISTORY), cases=digest_lf(CASES))
        outcome = measure(groups, not historical, create, fits, pools, words, earlier, pool)
        if historical:
            reference = json.loads(position.OUTPUT.read_bytes())
            if reference["raw"]["matched"] != outcome["matched"]:
                raise ValueError("Earlier raw results changed")
            for k in ("unchanged", "matched"):
                if reference["scores"][k]["rows"] != json.loads(json.dumps(outcome["scores"][k]["rows"])):
                    raise ValueError("Earlier chat results changed")
        return dict(hashes=hashes, training=audit_rows, sources=sources, **outcome, **extra)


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
