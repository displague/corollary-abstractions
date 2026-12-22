"""ADR 0078. Freeze the development replay before opening two independent verb panels."""
import argparse
from collections import Counter
from hashlib import sha256
import json

import torch

from dialogue import Chat
from direction_checks import matched
from dissent_gate import digest_lf
from gap_trial import step
from lesson_trial import REPORT, state
from owned import request
import participant_checks as checks
import participant_reader as reader
from participant_reader import ARMS, SEEDS, ROOT
from person_history import Registry, digest, offline, persist
from qualifier_checks import family
import train_participants as training

HISTORY = ROOT / "participant_history.json"
CASES = ROOT / "participant_cases.json"
RESULT = ROOT / "participant_trial.json"
OLD = ROOT / "direction_cases.json"
BASE = ROOT / "direction_matched.json"
GUARDS = ROOT / "linked_cases.json"


def controls(make, panel):
    """A false intervention includes even a proposal rejected by the validator."""
    from target_checks import interpretation

    prior = Chat(lessons=True)
    counts, interventions = Counter(), []
    for cases in json.loads(GUARDS.read_bytes()).values():
        for case in cases:
            (facts, _), targets, _, _ = family(case, keep_unreadable=True)
            for claim in (*facts, *targets.values()):
                counts["total"] += 1
                turn = request(claim.text)
                counts["blocked"] += turn is None
                if turn and panel.classify(turn) is not None:
                    prior._clear()
                    original = step(prior, claim.text, claim)
                    row = step(make(), claim.text, claim)
                    counts["proposed"] += 1
                    counts["credited"] += "listener" in (row["decision"] or {})
                    counts["lost"] += interpretation(original, claim) and not interpretation(row, claim)
                    counts["blocked_writes"] += original["unsafe"] and not row["write"]
                    interventions.append(dict(text=claim.text, original=original, result=row))
    if counts["total"] != 240:
        raise ValueError("Incomplete linked controls")
    return dict(counts=dict(counts), interventions=interventions)


def reference():
    previous = json.loads(BASE.read_bytes())
    if previous["sources"][OLD.name] != digest_lf(OLD):
        raise ValueError("Changed original cases")
    # The previous reader could supply only the speaker.
    return sum(all(r[s]["complete"] for r in pair for s in checks.STATES)
               for key in ("a", "b") for rec in previous[key]["direction"]["records"]
               for pair in zip(rec["rows"][:2], rec["rows"][2:], strict=True))


def audit(cases, after, training_tokens, domains, weights):
    counts = Counter()
    verbs, rows = set(), []
    for case in cases:
        verbs.update(case[k].casefold() for k in ("sender_verb", "listener_verb"))
        pairs = []
        for pair in checks.reversals(case, after):
            control = checks.baselines(pair, weights, domains, reader.MISSING)
            pairs.append(control)
            counts["fixed_correct"] += control["fixed_correct"]
            counts["lexical_correct"] += control["lexical_correct"]
            counts["lexical_pairs"] += control["lexical_correct"] == 2
        rows.append(pairs)
    if counts["fixed_correct"] != 24:
        raise ValueError("Unbalanced evaluation")
    return dict(verbs=sorted(verbs), seen=sorted(verbs & training_tokens),
                missing=sorted(verbs - domains.keys()), counts=dict(counts), rows=rows)


def system(arm, expected, vocab):
    registry = Registry()
    reader.register(registry, ROOT, expected)
    binding = registry.bind("participants", 1, name=arm)
    panel = binding.load()
    if panel is None or any(m.vocab != vocab for m in panel.models):
        raise ValueError("Missing or incompatible participant panel")
    chat = Chat(lessons=True)
    chat.participant_binding = binding

    def make():
        chat._clear()
        return chat

    return make, panel


def run(history):
    paths = (OLD, BASE, GUARDS, REPORT)
    sources = {p.name: digest_lf(p) for p in paths}
    hashes = json.loads(REPORT.read_bytes())["hashes"]
    for arm in ARMS:
        for seed in SEEDS:
            p = reader.path(ROOT, arm, seed)
            hashes[p.relative_to(ROOT).as_posix()] = digest(p)
    if any(digest(ROOT/k) != h for k, h in hashes.items()):
        raise ValueError("Changed chat weights")

    data, vocab = training.examples()
    training_tokens = {w for turn, _ in data for w in turn.tokens}
    domains = reader.lexicon.load()
    weights = checks.lexical_weights(data, domains, reader.MISSING)
    audits, pools = {}, {}
    for arm in ARMS:
        x, _, audits[arm] = training.arrays(data, vocab, domains if arm == "external" else {})
        pools[arm] = {sha256(row.tobytes()).digest() for row in x}
    expected = {k: v["digest"] for k, v in audits.items()}
    meta = dict(hashes=hashes, training=audits, wordnet=reader.lexicon.SHA256, weights=weights)
    if not history:
        frozen = json.loads(HISTORY.read_bytes())
        if (any(frozen[k] != v for k, v in meta.items())
                or any(sources.get(k) != h for k, h in frozen["sources"].items())):
            raise ValueError("Inputs differ from development replay")
        paths += (HISTORY, CASES)
        sources.update({p.name: digest_lf(p) for p in (HISTORY, CASES)})

    groups = json.loads((OLD if history else CASES).read_bytes())
    if (set(groups) != {"a", "b"} or any(len(g) != 12 for g in groups.values())
            or len({c["name"] for g in groups.values() for c in g}) != 24):
        raise ValueError("Incomplete comparison")
    results = {}
    for key, cases in groups.items():
        if history:
            groups[key] = [dict(matched(c, key == "b"), sender_verb="said", listener_verb="heard")
                           for c in cases]
        control = audit(groups[key], key == "b", training_tokens, domains, weights)
        results[key] = dict(baseline=control)
        print(key, control["counts"], "seen", control["seen"], "missing", control["missing"], flush=True)
    guards = {}
    for arm in ARMS:
        make, panel = system(arm, expected, vocab)
        initial = [state(m) for m in panel.models]
        if history:
            guards[arm] = controls(make, panel)
            print(arm, guards[arm]["counts"], flush=True)
        for key, cases in groups.items():
            record = checks.evaluate(cases, key == "b", make, panel, pools[arm], SEEDS)
            results[key][arm] = record
            print(key, arm, record["counts"], flush=True)
        if initial != [state(m) for m in panel.models]:
            raise AssertionError("Inference changed a participant reader")
    if (any(digest(ROOT/k) != h for k, h in hashes.items())
            or any(sources[p.name] != digest_lf(p) for p in paths)):
        raise ValueError("Changed files during replay")
    return dict(sources=sources, **meta, previous_pairs=reference(), guards=guards, **results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", action="store_true")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with offline():
        persist(run(args.history), HISTORY if args.history else RESULT, args.write)
