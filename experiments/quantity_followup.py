"""Measure the follow-up scorer on a second set and inspect old regressions."""

import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import torch

from quantity_reader import DIRECTORY, SEEDS, consensus, parse
from quantity_links import linked
from quantity_trial import PROMPTS, RESULTS, count_only, evaluate, generate, unrelated

REPORT = RESULTS / "quantity_followup.json"
SECOND = RESULTS / "quantity_round2.json"


def run(directory):
    cases = json.loads(SECOND.read_bytes())
    prior = json.loads(PROMPTS.read_bytes())
    questions = [q["text"] for d in cases for q in d]
    learned = {r.text.words for r in generate()}
    readers = [linked(directory, seed) for seed in SEEDS]
    original = [r.reader for r in readers]
    report = {
        "overlap": sum(1 for q in questions if (t := parse(q)) and t.words in learned),
        "hashes": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                   for seed in SEEDS for p in (directory / f"mixed-{seed}.pt", directory / f"links-{seed}.pt")},
        "readers": {},
    }

    def score(label, decide):
        predict = lru_cache(maxsize=512)(decide)
        result = evaluate(cases, predict)
        result["prior_negatives"] = unrelated(predict, parse(prior["anchor"]), prior["unrelated"])
        result["development_pairs"] = evaluate(prior["contrasts"], predict)["paired"]
        report["readers"][label] = result
        print(label, "kind", result["kind_correct"], "edit", result["edit_correct"],
              "new", result["new_correct"], "whole", result["whole_correct"],
              "wrong new to edit", result["new_as_edit"], "prior negatives",
              24-len(result["prior_negatives"]["pass"]))

    score("count", count_only)
    for seed, reader in zip(SEEDS, readers, strict=True):
        score(f"mixed-{seed}", reader.reader.predict)
        score(f"linked-{seed}", reader.predict)
    score("mixed-agreement", lambda t, p: consensus(original, t, p)[0])
    score("linked-agreement", lambda t, p: consensus(readers, t, p)[0])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=DIRECTORY)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    text = json.dumps(run(args.weights), separators=(",", ":"), sort_keys=True) + "\n"
    if args.write:
        REPORT.write_bytes(text.encode())
    if args.check and text != REPORT.read_text(encoding="utf-8"):
        raise SystemExit("Scores or checkpoints changed")


if __name__ == "__main__":
    main()
