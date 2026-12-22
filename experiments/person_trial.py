"""ADR 0058. Test speaker addresses separately from complete offline answers."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import quantiles

import torch

from gap_trial import ROOT, Probe, digest_lf, factory, offline, persist, request
from owned import SpeakerInput
from person_chat import chats, controls, targets
from person_history import OUTPUT as HISTORY, models
from person_reader import ARMS, SEEDS
from train_people import ARCHIVE, examples, key

CASES = ROOT/"person_cases.json"
OUTPUT = ROOT/"person_trial.json"
MEMORIES = ("present", "absent", "empty", "shift")
SHORTCUTS = ("first", "second", "suffix", "identity")


def example(case, text, memory):
    a, b, c = (p.casefold() for p in case["people"])
    turn = request(text)
    if turn is None:
        return None
    names = frozenset((a, b, c))
    if memory == "absent":
        names = names - {b}
    elif memory == "empty":
        names = frozenset()
    elif memory == "shift":
        names = frozenset(turn.tokens[(i+1) % len(turn.tokens)]
                          for i, w in enumerate(turn.tokens) if w in names)
    elif memory != "present":
        raise ValueError("Unknown person intervention")
    return SpeakerInput(turn, names)


def shortcut(label, x):
    if label in ("first", "second"):
        return int(label == "second")
    if label not in ("suffix", "identity"):
        raise ValueError("Unknown control")
    positions = [i for i, word in enumerate(x.turn.tokens[:2])
                 if (not word.endswith("ly") if label == "suffix" else word in x.people)]
    return positions[0] if len(positions) == 1 else None


def audit(groups, rows, vocab, english):
    if set(groups) != {"ba", "bb"} or any(len(v) != 12 for v in groups.values()):
        raise ValueError("Missing families")
    cases = {}
    stimuli = {m: [] for m in MEMORIES}
    for group, data in groups.items():
        counts = Counter()
        for i, c in enumerate(data):
            a, b, observer = (p.casefold() for p in c["people"])
            if (not c["adverb"].isalpha() or c["adverb"] != c["adverb"].casefold()
                    or c["adverb"] in (a, b, observer)):
                raise ValueError("Invalid modifier")
            counts["name_ly"] += b.endswith("ly")
            counts["reverse_name_ly"] += a.endswith("ly")
            counts["modifier_ly"] += c["adverb"].endswith("ly")
            counts["both_ly"] += b.endswith("ly") and c["adverb"].endswith("ly")
            counts["known_alias"] += c["word"] in vocab
            counts["known_term"] += c["name"] in vocab
            counts["english_modifier"] += c["adverb"] in english
            for j, text in enumerate(c["turns"]):
                t = request(text)
                if not t:
                    counts["blocked"] += 1
                    continue
                if (t.tokens.count(c["unit"]) != 1 or t.tokens.count(c["name"]) != 1
                        or (j >= 9 and [n for _, n in t.quantities] != [c["limits"][3]])):
                    raise ValueError(f"Invalid stimulus {group}{i+1}/{j}")
            for order in (False, True):
                _, reports, _, _, _ = targets(c, i, order)
                for j, f in enumerate(reports):
                    data_point = example(c, f.text, "present")
                    if not data_point:
                        counts["blocked_reports"] += 1
                        continue
                    tokens = data_point.turn.tokens
                    if (tokens.index(f.speaker) != int(order ^ bool(j))
                            or tokens.count(observer) != int(group == "bb")):
                        raise ValueError("Unexpected speaker or bystander")
                    for mode in MEMORIES:
                        x = example(c, f.text, mode)
                        stimuli[mode].append(x)
                        if mode == "shift":
                            expected = [w in data_point.people for w in tokens]
                            effective = [w in x.people for w in tokens]
                            counts["shift_mismatch"] += effective != expected[-1:] + expected[:-1]
                    counts["english_speaker"] += f.speaker in english
        cases[group] = dict(counts)
    training = {}
    for arm in ARMS:
        pool = {key(x, vocab, english, arm) for x, _ in rows}
        training[arm] = {}
        for mode, data in stimuli.items():
            tests = [key(x, vocab, english, arm) for x in data]
            training[arm][mode] = dict(distinct=len(set(tests)), overlap=sum(t in pool for t in tests))
    return dict(cases=cases, training=training, reports=len(stimuli["present"]))


def addresses(groups, owner, panels):
    methods = {arm: panel for arm, panel in panels.items()}
    for arm, panel in panels.items():
        for seed, net in zip(SEEDS, panel.models, strict=True):
            methods[f"{arm}-{seed}"] = net
    out = {}
    for mode in MEMORIES:
        counts = {k: Counter() for k in (*SHORTCUTS, "original", *methods)}
        records = {}
        for group, cases in groups.items():
            for i, c in enumerate(cases):
                family = []
                for order in (False, True):
                    _, reports, _, _, _ = targets(c, i, order)
                    for j, f in enumerate(reports):
                        x = example(c, f.text, mode)
                        goal = int(order ^ bool(j))
                        positions = dict.fromkeys(counts)
                        if x:
                            positions.update({k: shortcut(k, x) for k in SHORTCUTS})
                            original = owner.classify(x.turn)
                            p = getattr(original, "speaker", -1)
                            positions["original"] = p if p >= 0 else None
                            for k, reader in methods.items():
                                vote = reader.classify(x)
                                positions[k] = vote.index if vote else None
                        for k, value in positions.items():
                            counts[k]["right" if goal == value else
                                      "miss" if value is None else "wrong"] += 1
                        family.append(dict(goal=goal, positions=positions))
                for k, stats in counts.items():
                    for j, label in enumerate(("b", "a")):
                        stats[label] += all(r["positions"][k] == r["goal"] for r in family[j::2])
                    stats["families"] += all(r["positions"][k] == r["goal"] for r in family)
                records[f"{group}{i+1}"] = family
        out[mode] = dict(counts=counts, rows=records)
        print(mode, [(k, counts[k]["families"], counts[k]["wrong"]) for k in
                     (*SHORTCUTS, "original", *panels)], flush=True)
    return out


def run(groups, archive, recorded=None):
    with models() as (hashes, prior, pointer, panels):
        if hashes != json.loads(HISTORY.read_bytes())["hashes"]:
            raise ValueError("Changed checkpoints")
        vocab = pointer.vocab
        english = prior["concepts"].models[0].vocab
        info = audit(groups, examples(archive, vocab), vocab, english)
        print(info, flush=True)
        scores = addresses(groups, prior["owners"], panels)
        paths, timing = {}, {}
        probe = Probe(vocab, prior["owners"], pointer)
        for name, reader in {"original": None, **panels}.items():
            make = factory(dict(prior, speaker=reader) if reader else prior, probe)
            paths[name] = dict(controls=controls(make, groups))
            times = []
            for mode in ("present", "absent"):
                paths[name][mode] = {}
                for kind in ("familiar", "taught"):
                    result = chats(make, groups, taught=kind == "taught", omit=mode == "absent",
                                   times=times, keep=name in ("original", "combined"))
                    paths[name][mode][kind] = result
                    stats = result["counts"]
                    print(name, mode, kind, *(stats[k] for k in
                          ("complete", "complete_pairs", "exact_pairs", "wrong_names", "unsafe")),
                          flush=True)
            p95 = quantiles(times, n=20, method="inclusive")[-1]
            timing[name] = recorded[name] if recorded else p95
            print(name, "warm p95 ms", round(p95, 2), flush=True)
        return dict(hashes=hashes, design=info, addresses=scores, paths=paths, warm_p95_ms=timing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ARCHIVE)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        result = run(json.loads(CASES.read_bytes()), args.archive,
                     json.loads(OUTPUT.read_bytes())["warm_p95_ms"] if args.check else None)
        result.update(cases_sha256_lf=digest_lf(CASES), history_sha256_lf=digest_lf(HISTORY))
        persist(result, OUTPUT, args.write)


if __name__ == "__main__":
    main()
