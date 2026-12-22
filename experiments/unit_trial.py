"""ADR 0090. Keep routed, supplied-role and question-only evidence separate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

import torch

import role_chat
import transfer_units as units
from transfer_blind import CASES as OLD
from transfer_ledger import Ledger
from transfer_roles import tokens
from transfer_unit_probe import probe
from unit_blind import CASES
from unit_oracle import CONTROL_EVENTS, FRAMES, PAIRS, UNITS

PUBLIC = role_chat.public
DATA = {k: (turns, answers) for k, turns, answers in CASES}
REPORT = PUBLIC.WEIGHTS/"unit_trial.json"
REFERENCE = PUBLIC.WEIGHTS/"unit_reference.json"


def changed_frame(key, other):
    turns, _ = DATA[key]
    contrast, _ = DATA[other]
    if turns[:-2] != contrast[:-1]:
        raise ValueError("Different event history")
    frame = FRAMES[key][0]
    people = {tokens(turns[0])[frame[i]] for i in (1, 2)}
    target, = [i for i, word in enumerate(tokens(contrast[-1])) if word in people]
    return FRAMES[key][:-2] + ((2, -1, -1, -1, -1, target),)


def correct(values, key):
    return tuple(values[key]) == tuple(map(str, DATA[key][1]))


def counts(values):
    def number(x):
        return x not in (None, "unknown")

    hits = wrong = both = contrasts = mismatch = 0
    for key, other in PAIRS:
        for guess, target in zip(values[key], DATA[key][1], strict=True):
            hits += guess == str(target)
            wrong += number(guess) and guess != str(target)
        both += correct(values, key)
        false = number(values[other][0])
        mismatch += false
        contrasts += correct(values, key) and not false
    return dict(right=hits, wrong=wrong, unscored=24-hits-wrong, both=both,
                contrasts=contrasts, wrong_unit=mismatch,
                other_controls=sum(number(v[0]) for k, v in values.items() if k not in UNITS))


def score(rows, field="value"):
    totals = role_chat.paired(rows, field, cases=CASES)
    values = {k: [row[field] for row in rows[k][-len(answers):]] for k, _, answers in CASES}
    stats = counts(values)
    if (totals["false_numbers"] != stats["wrong_unit"]+stats["other_controls"] or
            totals["correct"] != stats["right"] or totals["wrong"] != stats["wrong"]):
        raise ValueError("Scoring disagreement")
    stats.update({k: totals[k] for k in ("unsolicited", "explicit_unknown", "p50_ms", "p95_ms")})
    return dict(counts=stats, values=values)


def supplied(make):
    values = {}
    for key, other in PAIRS:
        for name, frames in ((key, FRAMES[key]), (other, changed_frame(key, other))):
            ledger = make()
            turns, gold = DATA[name]
            results = [ledger.apply(raw, frame) for raw, frame in zip(turns, frames, strict=True)]
            values[name] = [None if r.value is None else str(r.value) for r in results[-len(gold):]]
    return {k: v for k, v in counts(values).items() if k != "other_controls"}


def positions(readers):
    guesses = {}
    for key, gold in UNITS.items():
        questions = DATA[key][0][-len(gold):]
        guesses[key] = [units.request(raw, readers) for raw in questions]
    matches = sum(x == y for k, expected in UNITS.items() for x, y in zip(guesses[k], expected, strict=True))
    return dict(exact=matches, implicit=sum(v == units.IMPLICIT for row in guesses.values() for v in row),
                rejected=sum(v == units.REJECT for row in guesses.values() for v in row), guesses=guesses)


def replay(base, models):
    words = tuple(models[f"words-{s}"] for s in units.SEEDS)
    shape = tuple(models[f"shape-{s}"] for s in units.SEEDS)
    variants = [("ungated", (), None), ("mention", (), "mention"), ("mention_regular", (), "mention_regular"),
                *((k, (model,), "strict") for k, model in models.items()),
                ("shape", shape, "strict"), ("strict", words, "strict"), ("regular", words, "regular")]
    result = {}
    for name, readers, policy in variants:
        adapter = units.Candidate(base, readers, policy=policy) if policy else base
        chat = role_chat.Chat(profile="reuse", candidate=adapter)
        chat.reply("reset")
        if chat.local:
            raise ValueError("Unexpected local model")
        fresh = role_chat.dialogues(chat, CASES)
        metrics = score(fresh)
        labels = {**FRAMES, **CONTROL_EVENTS, **{other: changed_frame(k, other) for k, other in PAIRS}}
        if set(fresh) != set(labels):
            raise ValueError("Missing event checks")
        metrics["incorrect_proposals"] = []
        for k, frames in labels.items():
            for row, expected in zip(fresh[k], frames, strict=True):
                for proposal in row["proposals"]:
                    if tuple(proposal) != expected:
                        metrics["incorrect_proposals"].append(k)
        metrics["supplied"] = supplied(lambda: units.UnitLedger(readers, policy=policy) if policy else Ledger())
        if readers:
            metrics["pointers"] = positions(readers)
        earlier = role_chat.dialogues(chat, OLD)
        old = role_chat.paired(earlier)
        # Manual audit of the opened scripts. One second question repeats the noun.
        old["implicit_correct"] = sum(earlier[k][-1]["value"] == str(gold[-1])
                                      for k, _, gold in OLD if len(gold) == 2 and k != "mixed-4")
        metrics["opened"] = {k: v for k, v in old.items() if not k.endswith("_ms")}
        swaps = list(probe(chat, PUBLIC.extract))
        metrics["opened"]["changed_unit_numbers"] = sum(x is not None for _, _, x, _ in swaps)
        metrics["opened"]["first_correct"] = sum(x == gold for _, x, _, gold in swaps)
        result[name] = metrics
        print(name, metrics["counts"], metrics["supplied"], metrics.get("pointers", {}).get("exact"),
              old["correct"], metrics["opened"]["changed_unit_numbers"], flush=True)
    return result


def stable(rows):
    return {k: {**v, "counts": {m: n for m, n in v["counts"].items() if not m.endswith("_ms")}}
            for k, v in rows.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", type=Path, nargs="?", const=REPORT)
    group.add_argument("--out", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    ref = json.loads(REFERENCE.read_bytes())
    prior = json.loads((PUBLIC.WEIGHTS/"transfer_reference.json").read_bytes())
    if (ref["files"] != prior["files"] or ref["instruction"] != prior["instruction"]
            or ref["cases"] != sha256(json.dumps(CASES).encode()).hexdigest()
            or set(ref["dialogues"]) != set(DATA)):
        raise ValueError("Changed reference")
    with torch.inference_mode(), patch("socket.socket.connect", side_effect=AssertionError("Network")):
        runs = replay(role_chat.Candidate(), units.load_models())
    saved = dict(cases=sha256(json.dumps(CASES).encode()).hexdigest(),
                 reference=score(ref["dialogues"]), last=score(ref["dialogues"], "last"))
    print("reference", saved["reference"]["counts"], saved["last"]["counts"])
    if args.check:
        old = json.loads(args.check.read_bytes())
        if stable(old.pop("runs")) != stable(runs) or saved != old:
            raise ValueError("Changed unit trial")
    else:
        with args.out.open("x", encoding="utf8", newline="\n") as out:
            json.dump(dict(**saved, runs=runs), out, indent=2, sort_keys=True)
            out.write("\n")


if __name__ == "__main__":
    main()
