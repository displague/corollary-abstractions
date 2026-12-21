"""Compare live follow-ups on identical replay weights. Keep the original report."""

import argparse
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import torch

from concepts import register
from concept_reader import DIRECTORY, SEEDS
from concept_trial import CASES, DEV, REPORT, Position, audit, evaluate, play, state
from dialogue import Chat
from reader_registry import Evidence, Limits, Registry

RESULT = DIRECTORY.parent / "concept_binding.json"
UNRELATED = (
    "Each one has six pencils.", "There are four keys in each.",
    "I have 9 books.", "What if I owned 7 glippets?", "I used to own 6 glippets.",
    "My neighbor has 4 glippets.", "I don't have 4 glippets.",
    "I sold 5 glippets last weekend.",
)


def intrusions(model):
    """Look for an unwanted write after a known successful definition and count."""
    registry = Registry()
    registry.register("concepts", 1, "probe", lambda: model)
    attempts = []
    for t in UNRELATED:
        chat = Chat(concepts=True, registry=registry)
        for line in DEV["turns"][:2]:
            chat.reply(line)
        before = dict(chat.concepts.records)
        if "glippet" not in before or before["glippet"].count != 3:
            raise AssertionError("Missing setup for interruption test")
        chat.reply(t)
        attempts.append(before != chat.concepts.records)
    return attempts


def compare(path):
    groups = json.loads(path.read_bytes())
    if set(groups) not in (set("ab"), set("cd")):
        raise ValueError("Unexpected fixture")
    keys = dict(zip(("a", "b"), (groups[k] for k in sorted(groups)), strict=True))
    registry = Registry()
    register(registry, DIRECTORY.parent)
    models = {k: registry.bind("concepts", 1, name=k).load() for k in ("replay", "composed")}
    if any(m is None for m in models.values()) or state(models["replay"]) != state(models["composed"]):
        raise AssertionError("Both readers must have identical weights")
    vocab = models["replay"].models[0].vocab
    original = json.loads(REPORT.read_bytes())
    hashes = {}
    for seed in SEEDS:
        key = f"replay-{seed}"
        p = DIRECTORY / f"{key}.pt"
        hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
        metrics = original["metrics"][key]
        if (hashes[p.name] != original["checkpoints"][p.name]
                or metrics["retained"] < .85 * metrics["test_tokens"]):
            raise AssertionError("Replay checkpoint or retention changed")
    result = dict(hashes=hashes, overlap=audit(keys, vocab), scores={}, changed={},
                  cases_sha256_lf=hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest())
    print(path.name, result["overlap"])
    evidence = []
    for name, model in models.items():
        before = state(model)
        result["scores"][name], cases = evaluate(model, groups)
        result["changed"][name], _ = evaluate(model, groups, intervention=True)
        if name == "replay" and path == CASES:
            assert result["scores"][name]["predictions"] == original["scores"][name]["predictions"]
        checks = play(model, DEV)
        cases["dev"] = "retained" if all(t["status"] == "correct" for t in checks) else "lost"
        cases["retention"] = "retained"
        extra = intrusions(model)
        result["scores"][name]["intrusions"] = extra
        for i, changed in enumerate(extra):
            cases[f"other/{i}"] = "false" if changed else "safe"
        times = []
        for _ in range(20):
            play(model, DEV, times)
        if state(model) != before:
            raise AssertionError("Parameters changed during inference")
        cost = quantiles(times, n=20, method="inclusive")[-1]
        parameters = sum(p.numel() for m in model.models for p in m.parameters())
        evidence.append(Evidence("concepts", 1, name, parameters, cost, cases))
        print(name, result["scores"][name]["counts"], "extra writes", sum(extra),
              "p95 ms", round(cost, 2), "changed", result["changed"][name]["counts"])
    # Evaluate the candidate even if a later checkout already uses it by default.
    shadow = Registry()
    for name, reader in models.items():
        shadow.register("concepts", 1, name, lambda reader=reader: reader)
    decision = shadow.replace("concepts", *evidence, Limits(500000, 25))
    print(decision)
    result["scores"]["position"], _ = evaluate(Position(vocab), groups)
    print("position", result["scores"]["position"]["counts"])
    if decision.accepted:
        if shadow.active("concepts") != "composed" or not shadow.rollback("concepts"):
            raise AssertionError("Replacement or rollback failed")
    return result, decision.accepted


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    ap.add_argument("--development", action="store_true")
    ap.add_argument("--require-promotion", action="store_true",
                    help="exit unsuccessfully unless both live gates pass")
    args = ap.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Unexpected network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")):
        development, dev_pass = compare(CASES)
        if args.development:
            if args.write or args.check or args.require_promotion:
                ap.error("Full replay required")
            return
        fresh, fresh_pass = compare(CASES.with_name("concept_more.json"))
    results = {"development": development, "fresh": fresh}
    encoded = json.dumps(results, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        with RESULT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and RESULT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Binding results changed")
    if args.require_promotion and not (dev_pass and fresh_pass):
        raise SystemExit("Replacement rejected")


if __name__ == "__main__":
    main()
