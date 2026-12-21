"""Score fixed checkpoints and the symbolic editor on the same proposed plan."""

import argparse
from dataclasses import replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path

import torch

from grammar_controls import pairs
from quantity_memory import Rate, Span
from rate_grammar import DIRECTORY, SEEDS, apply, literals, load
from rate_scenario import Scenario
from train_rate_grammar import examples

RESULTS = Path(__file__).parent / "results"
REPORT = RESULTS / "rate_grammar.json"


def scenario():
    s = Scenario("walking", Rate(Fraction(13), "mile", "day", "usual"), Span(Fraction(60), "day"))
    s.history.append(replace(s.current, rate=replace(s.current.rate, value=Fraction(20))))
    return s


def state(plan):
    if plan is None:
        return None
    return [str(plan.rate.value), plan.rate.unit, plan.rate.per, str(plan.span.value),
            plan.span.unit, plan.rest_every, plan.rest_start_day]


def target(program):
    """Independent oracle for the fixed test start, with no learned decoder."""
    if not program:
        return None
    rate, days, off = Fraction(20), Fraction(60), 0
    for role, factor in program:
        if role == "undo":
            rate = Fraction(13)
        elif role == "off":
            off = int(factor)
        elif role == "rate":
            rate *= Fraction(factor)
        elif role == "span":
            days *= Fraction(factor)
        else:
            raise ValueError(role)
    return [str(rate), "mile", "day", str(days), "day", off, 0]


def symbolic(text):
    s = scenario()
    before = list(s.history)
    key = " ".join(text.casefold().replace("’", "'").strip(" .?!").split())
    s.reply(key)
    return state(s.current) if before != s.history else None


def cases():
    fresh = json.loads((RESULTS / "rate_grammar_questions.json").read_bytes())
    contrasts = [{"text": text, "program": program}
                 for a, x, b, y in pairs() for text, program in ((a, x), (b, y))]
    return {"fresh": fresh, "pairs": contrasts}


def score(rows, model=None, *, paired=False):
    changes, exact, correct = {}, [], []
    wrong, declines, false_positives = [], [], []
    for n, row in enumerate(rows, 1):
        text, gold = row["text"], row["program"]
        if model is None:
            change = actual = symbolic(text)
        else:
            change = model.read(text)
            actual = state(apply(change, scenario().history))
            if change == gold:
                exact.append(n)
        if change:
            changes[n] = change
        if actual == target(gold) and bool(gold) == bool(change):
            correct.append(n)
        elif not change:
            declines.append(n)
        elif not gold:
            false_positives.append(n)
        else:
            wrong.append(n)

    report = {"state_correct": len(correct), "wrong_edit": wrong,
              "missed_edit": declines, "false_positive": false_positives,
              "predictions": changes}
    if model is not None:
        report["exact_program"] = len(exact)
    if paired:
        report["both_correct"] = [n for n in range(1, len(rows)//2 + 1)
                                  if 2*n-1 in correct and 2*n in correct]
    else:
        for label, subset in (
            ("compound_undo", [i for i, row in enumerate(rows, 1)
                               if len(row["program"]) > 1 and row["program"][0][0] == "undo"]),
            ("no_change", [i for i, row in enumerate(rows, 1) if not row["program"]]),
        ):
            report[label] = [sum(n in correct for n in subset), len(subset)]
    return report


def evaluate(directory):
    train = examples()
    vocab = {word for row in train for word in row}
    report = {"train_count": len(train), "readers": {}}
    split = cases()
    for name, rows in split.items():
        words = [tuple(w for w, _ in literals(row["text"])) for row in rows]
        report[name] = {
            "turns": len(rows),
            "normalized_overlap": [n for n, seq in enumerate(words, 1) if seq in train],
            "unseen_words": [n for n, seq in enumerate(words, 1)
                             if any(w[0].isalpha() and w not in vocab for w in seq)],
            "negative": sum(not row["program"] for row in rows),
        }
        for row in rows:
            expected = target(row["program"])
            plan = apply(row["program"], scenario().history)
            if expected != state(plan):
                raise ValueError("gold and interpreter disagree")
            if expected:
                off = expected[5]
                active = sum(not off or day % off != 0 for day in range(1, int(expected[3])+1))
                if plan.amount() != active * Fraction(expected[0]):
                    raise ValueError("calendar and interpreter disagree")
    # Post-inspection sensitivity. Keep every original case in the primary score.
    reading = {2, 15, 16, 20, 31}
    ambiguous = {11, 17}
    def pattern(text):
        return tuple(w if w in vocab else "<unk>" for w, _ in literals(text))
    reordered = {i for i, (a, _, b, _) in enumerate(pairs(), 1) if pattern(a) != pattern(b)}
    report["sensitivity"] = {"reading": sorted(reading), "ambiguous_prior": sorted(ambiguous),
                             "different_input_pairs": sorted(reordered)}
    readers = {"rules": None}
    for seed in SEEDS:
        for architecture in ("gru", "bag"):
            label = f"{architecture}-{seed}"
            readers[label] = directory / f"{label}.pt"
    for label, path in readers.items():
        model = load(path) if path else None
        record = {name: score(rows, model, paired=name == "pairs") for name, rows in split.items()}
        f = record["fresh"]
        failed = set(f["wrong_edit"] + f["missed_edit"] + f["false_positive"])
        both = set(record["pairs"]["both_correct"])
        record["sensitivity"] = {
            "walking_only": len(split["fresh"]) - len(failed | reading),
            "unambiguous_pairs": len(both - ambiguous),
            "different_input_pairs": len(both & reordered),
        }
        if model is not None:
            if model.architecture != label.split("-")[0] or set(model.vocabulary) != vocab | {"<pad>", "<unk>"}:
                raise ValueError(f"unexpected checkpoint for {label}")
            record["parameters"] = sum(p.numel() for p in model.parameters())
            record["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        report["readers"][label] = record
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=DIRECTORY)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    result = evaluate(args.weights)
    encoded = json.dumps(result, indent=2) + "\n"
    for label, record in result["readers"].items():
        f, p = record["fresh"], record["pairs"]
        print(label, "fresh", f["state_correct"], "wrong", len(f["wrong_edit"]),
              "miss", len(f["missed_edit"]), "false positive", len(f["false_positive"]),
              "compound undo", f["compound_undo"], "pairs", p["both_correct"])
    if args.write:
        REPORT.write_bytes(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Checkpoint digests or results changed")


if __name__ == "__main__":
    main()
