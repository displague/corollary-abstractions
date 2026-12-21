"""Reproduce the frozen quantity conversation comparison on CPU."""

import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import torch

from operand_reader import partition
from word_problem_pairs import rows
from quantity_reader import DIRECTORY, SEEDS, NUM, PASS, Text, batch, consensus, load, parse
from score_quantity_dialogues import evaluate
from train_quantity_reader import generate

RESULTS = Path(__file__).parent / "results"
PROMPTS = RESULTS / "quantity_dialogues.json"
REPORT = RESULTS / "quantity_trial.json"


def count_only(text, prior):
    if len(text.values) > 1:
        return ("new", 0, 1, -1)
    if prior:
        return ("edit", 0, 0)
    return PASS


def product_only(reader, split):
    """Measure the raw factor head on the same old digit-only benchmark."""
    records = [(Text(words, tuple(range(1, words.count(NUM)+1))), None) for words, _ in split]
    with torch.inference_mode():
        logits = reader(*batch(records, reader.vocab))[1]
    predictions = [tuple(sorted(pair)) for pair in logits.topk(2).indices.tolist()]
    return sum(p == label for p, (_, label) in zip(predictions, split, strict=True))


def test_reader(reader, samples):
    # A current-turn-only control. Prior slot count and content are constant,
    # independent of the real history. Identical follow-ups give identical inputs.
    fixed = Text((NUM,)*4, (0,)*4)
    by_turn = lru_cache(maxsize=512)(reader)
    return {name: evaluate(dialogues, by_turn) for name, dialogues in samples.items()} | {
        "paired_constant_context": evaluate(samples["contrasts"], lambda text, prior:
                                            by_turn(text, fixed if prior else None))}


def run(directory):
    benchmark = json.loads(PROMPTS.read_bytes())
    negatives = benchmark.pop("unrelated")
    context = parse(benchmark.pop("anchor"))
    overlap = {}
    report = {"overlap": overlap, "readers": {}}
    _, test, _ = partition(rows())
    questions = [turn for dialogues in benchmark.values() for dialog in dialogues for turn in dialog]
    for variant in ("mixed", "generated"):
        train = generate(variant == "mixed")
        seen = {row.text.words for row in train}
        overlap[variant] = sum(1 for q in questions if (t := parse(q["text"])) and t.words in seen)
        models = []
        for seed in SEEDS:
            name = f"{variant}-{seed}"
            path = directory / (name + ".pt")
            reader = load(path)
            models.append(reader)
            report["readers"][name] = {
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                "parameters": sum(p.numel() for p in reader.parameters()),
                "first_product": product_only(reader, test),
                **test_reader(reader.predict, benchmark),
            }
        def agreement(text, prior):
            return consensus(models, text, prior)[0]
        report["readers"][variant + "-agreement"] = test_reader(agreement, benchmark)
        for name, decide in [(f"{variant}-{s}", m.predict) for s, m in zip(SEEDS, models, strict=True)] + [
                (variant+"-agreement", agreement)]:
            report["readers"][name]["unrelated"] = unrelated(decide, context, negatives)
    report["readers"]["count"] = test_reader(count_only, benchmark)
    report["readers"]["count"]["unrelated"] = unrelated(count_only, context, negatives)
    report["reference"] = {"internal": len(test), "first_two": sum(y == (0, 1) for _, y in test)}
    return report


def unrelated(decide, context, texts):
    results = {(i+1): decide(t, context)[0] if (t := parse(raw)) else "pass" for i, raw in enumerate(texts)}
    return {k: [i for i, kind in results.items() if kind == k] for k in ("new", "edit", "pass")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=DIRECTORY)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true")
    action.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    report = run(args.weights)
    print("normalized overlap", report["overlap"])
    for name, result in report["readers"].items():
        outcomes = [result[k] for k in ("chains", "contrasts", "rates")]
        print(name, "product", result.get("first_product"), "pairs",
              result["contrasts"]["paired"]["both_exact"], "fixed",
              result["paired_constant_context"]["paired"]["both_exact"],
              "intrusions", 24-len(result["unrelated"]["pass"]),
              {k: sum(r[k] for r in outcomes) for k in
               ("kind_correct", "new_correct", "edit_correct", "whole_correct")})
    # Compact turn traces preserve every prediction without repeating private input data.
    text = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        REPORT.write_bytes(text.encode())
    elif args.check and text != REPORT.read_text(encoding="utf-8"):
        raise SystemExit("Scores or checkpoints differ from the frozen run")


if __name__ == "__main__":
    main()
