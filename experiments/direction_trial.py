"""ADR 0077. Compare the same two attention panels on history and new reports."""
import argparse
from collections import Counter
from dataclasses import asdict
import json

import numpy as np
import torch

import direction_checks as checks
import direction_training as training
from dissent_gate import regressions as roster_losses
import linked_claims as fits
import linked_trial as previous
from linked_trial import Handoff, Registry, ROOT, digest, digest_lf, factory, offline, persist, reader, trial
from owned import request

ARMS = ("linked", "direction")
CASES = ROOT/"direction_cases.json"
HISTORY = ROOT/"direction_history.json"
OUTPUT = ROOT/"direction_trial.json"
MATCHED = ROOT/"direction_matched.json"


def history(makers, panels, pools, config, probe, prior):
    result = trial.binding_trial.history(makers, config, probe)
    older = json.loads(previous.HISTORY.read_bytes())
    baseline = result["scores"]["linked"]
    if json.loads(json.dumps(baseline)) != older["scores"]["linked"]:
        raise ValueError("Changed reference edits or assignments")
    result["edit_changes"] = previous.edit_changes(*(result["scores"][a]["edits"]["rows"] for a in ARMS))
    for name, comparison in previous.fresh(makers, panels, pools, arms=ARMS).items():
        scores = comparison["scores"]
        if json.loads(json.dumps(scores["linked"])) != prior[name]["scores"]["linked"]:
            raise ValueError("Changed reference chats")
        result[name] = dict(direction=scores["direction"], changes=comparison["changes"],
                            guards=previous.guard_losses(scores["linked"], scores["direction"]))
    return result


def raw(models, claim, pool):
    turn = request(claim.text)
    if turn is None:
        return dict(unreadable=True, exact=False, seen=False, votes=[False]*len(models)), None
    supplied = trial.supplied(claim)
    expected = reader.Binding("report", tuple(getattr(supplied, k) for k in trial.old.ROLES))
    votes = [m.classify(turn) for m in models]
    features = trial.features(turn, "attention", models[0])
    code = np.asarray(features, dtype="<i2").tobytes()
    return dict(unreadable=False, seen=code in pool, exact=reader.resolve(turn, votes) == as_report(expected),
                votes=[v == expected for v in votes], target=asdict(expected),
                readings=[asdict(v) if v else None for v in votes]), code


def as_report(binding):
    from owned import ReportReading
    return ReportReading("assert", "individual", "attributed", *binding.positions,
                         tentative=False, possible=False)


def evaluate(cases, after, make, models, pool):
    counts, records = Counter(), []
    for case in cases:
        claims = checks.family(case, after)
        rows, codes = [], {}
        for i, claim in enumerate(claims):
            vote, code = raw(models, claim, pool)
            counts["seen"] += vote["seen"]
            counts["unreadable"] += vote["unreadable"]
            counts["raw"] += vote["exact"]
            if code is not None:
                target = tuple(vote["target"]["positions"])
                codes.setdefault(code, set()).add(target)
            record = dict(raw=vote)
            for name in ("empty", "known"):
                r = record[name] = checks.conversation(make, case, claim, name == "known")
                for field in ("complete", "write", "wrong_speaker", "exact"):
                    counts[name+"_"+field] += r[field]
                counts[name+("_first" if i < 2 else "_second")] += r["complete"]
            rows.append(record)
        for name in ("empty", "known"):
            counts[name+"_families"] += all(r[name]["complete"] for r in rows)
        counts["both_families"] += all(r[s]["complete"] for r in rows for s in ("empty", "known"))
        counts["raw_families"] += all(r["raw"]["exact"] for r in rows)
        counts["conflicting_families"] += any(len(v) > 1 for v in codes.values())
        for i, seed in enumerate(reader.SEEDS):
            counts[str(seed)+"_families"] += all(r["raw"]["votes"][i] for r in rows)
        lengths = [len(checks.tokenize(c.text)) for c in claims]
        counts["source_first_shorter"] += lengths[0] < lengths[2]
        counts["source_first_longer"] += lengths[0] > lengths[2]
        counts["same_length"] += lengths[0] == lengths[2]
        records.append(dict(lengths=lengths, rows=rows))
    return dict(counts=dict(counts), records=records)


def shortcuts(cases, after, counts):
    """Score only who supplied the report. No address or memory claims."""
    rows, totals = [], Counter()
    for case in cases:
        predictions = []
        for claim in checks.family(case, after):
            tokens = checks.tokenize(claim.text)
            a, b = sorted(tokens.index(case[k].casefold()) for k in ("a", "b"))
            word = tokens[b-1]
            freq = counts.get(word, {})
            second = freq.get("second", 0) > freq.get("first", 0)
            correct = tokens[b if second else a] == claim.speaker
            predictions.append(dict(word=word, known=bool(freq), second=second, correct=correct))
            totals["correct"] += correct
            totals["unseen"] += not freq
        rows.append(predictions)
        totals["families"] += all(r["correct"] for r in predictions)
    return dict(rows=rows, counts=dict(totals))


def regressions(changes, x, y, name, target):
    """Check each turn even if both whole conversations already failed."""
    def events(record):
        row = record["statement"]
        speaker = (row["decision"] or {}).get("claim", {}).get("speaker")
        expected = record["expected_speaker"]
        yield row["write"] or row["lex"], row["attributed"] and speaker != expected
        for q in record["questions"]:
            yield q["write"] or q["lex"], q["attributed"]

    for old, new in zip(events(x), events(y), strict=True):
        changes[name+"_new_write"] += new[0] and not old[0]
        changes[name+"_new_wrong_speaker"] += new[1] and not old[1]
    changes[name+"_lost_complete"] += x["complete"] and not y["complete"]
    for a, b in zip(x["answers"], y["answers"], strict=True):
        changes[name+"_lost_reply"] += a == target and b != target


def fresh(makers, panels, pools, matched=False):
    groups = json.loads(CASES.read_bytes())
    if (set(groups) != {"a", "b"} or any(len(g) != 12 for g in groups.values())
            or len({r["name"] for g in groups.values() for r in g}) != 24):
        raise ValueError("Invalid groups")
    neighbors = training.neighbor_counts()
    result = dict(neighbors=neighbors)
    for key, cases in groups.items():
        if matched:
            cases = [checks.matched(c, key == "b") for c in cases]
        result[key] = dict(shortcuts=shortcuts(cases, key == "b", neighbors))
        if matched and result[key]["shortcuts"]["counts"] != dict(correct=24, families=0, unseen=0):
            raise ValueError("Changed shortcut result")
        for arm in ARMS:
            record = evaluate(cases, key == "b", makers[arm], panels[arm].models, pools[arm])
            result[key][arm] = record
            print(key, arm, record["counts"], flush=True)
        changes = Counter()
        for old, new in zip(*(result[key][a]["records"] for a in ARMS), strict=True):
            for x, y in zip(old["rows"], new["rows"], strict=True):
                for name, target in (("empty", "unknown"), ("known", "right")):
                    regressions(changes, x[name], y[name], name, target)
        result[key]["changes"] = dict(changes)
    return result


def run(historical, matched=False):
    prior = json.loads(previous.OUTPUT.read_bytes())
    inputs = (previous.OUTPUT, previous.HISTORY, previous.CASES)
    if not historical:
        inputs += (HISTORY, CASES)
    if matched:
        inputs += (OUTPUT,)
    sources = {p.name: digest_lf(p) for p in inputs}
    if any(sources[p.name] != prior["sources"][p.name] for p in (previous.HISTORY, previous.CASES)):
        raise ValueError("Earlier inputs changed")
    hashes, audits = dict(prior["hashes"]), {}
    if any(digest(ROOT/k) != v for k, v in hashes.items()):
        raise ValueError("Earlier checkpoint changed")
    with trial.label_trial.systems() as (base, _, _, combined, probe, nets, *_):
        if any(hashes.get(k) != h for k, h in base.items()):
            raise ValueError("Changed system")
        ref = nets["both"][0]
        registry = Registry()
        saved, _, _ = trial.previous.source()
        trial.label_binding.register(registry, ROOT, combined["owners"], saved["examples"])
        frozen = registry.bind("owners", 1, name="binding-frozen").load()
        if frozen is None:
            raise ValueError("Missing fallback")
        panels, makers, pools = {}, {}, {}
        for arm, version, source in (("linked", fits.LINKED, fits.rows),
                                     ("direction", fits.DIRECTION, training.rows)):
            x, _, audit = fits.arrays(ref.vocab, ref.english, source=source)
            if (audit["counts"] != prior["training"]["linked"]["counts"] or audit["conflicts"]
                    or arm == "linked" and audit != prior["training"]["linked"]):
                raise ValueError("Different training budget or changed reference")
            pools[arm] = {row.tobytes() for row in x}
            audits[arm] = audit

            def create(v=version, h=audit["digest"]):
                return reader.First([fits.load(ROOT, seed, h, v) for seed in reader.SEEDS], frozen)

            for seed in reader.SEEDS:
                file = fits.path(ROOT, seed, version)
                hashes[file.relative_to(ROOT).as_posix()] = digest(file)
            registry.register("owners", 1, arm, create)
            panel = panels[arm] = registry.bind("owners", 1, name=arm).load()
            if panel is None:
                raise ValueError("Missing "+arm)
            config = dict(combined, owners=panel, speaker=Handoff(panel.models, combined["speaker"]))
            makers[arm] = factory(config, probe)
        models = [*frozen.models, *(m for p in panels.values() for m in p.models)]
        before = [trial.label_trial.fingerprint(m) for m in models]
        meta = dict(training=audits, hashes=hashes)
        if historical:
            result = history(makers, panels, pools, config, probe, prior)
        else:
            saved = json.loads(HISTORY.read_bytes())
            if (any(saved[k] != v for k, v in meta.items())
                    or any(sources[k] != h for k, h in saved["sources"].items())):
                raise ValueError("Different training or checkpoints")
            if matched:
                reference = json.loads(OUTPUT.read_bytes())
                if (any(reference[k] != v for k, v in meta.items())
                        or any(sources[k] != v for k, v in reference["sources"].items())):
                    raise ValueError("Changed earlier comparison")
            result = fresh(makers, panels, pools, matched)
            older = json.loads(previous.HISTORY.read_bytes())
            result["linked_regressions"] = roster_losses(older["roster"], saved["roster"])
        if (before != [trial.label_trial.fingerprint(m) for m in models]
                or any(digest(ROOT/k) != h for k, h in hashes.items())
                or any(digest_lf(p) != sources[p.name] for p in inputs)):
            raise ValueError("Changed sources or weights")
    return dict(sources=sources, **meta, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--history", action="store_true")
    selection.add_argument("--matched", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        target = HISTORY if args.history else MATCHED if args.matched else OUTPUT
        persist(run(args.history, args.matched), target, args.write)
