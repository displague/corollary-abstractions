"""ADR 0088. No remote calls, fitting, test labels in routing or benchmark replies in output."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import torch

from counted_classes import agree, count
from inventory_blind import CASES
import inventory_reader as reader
import noun_facts
import public_chat

REPORT = reader.DIRECTORY.parent/"inventory_trial.json"


def evaluate(rows, models, index, paired=False):
    outcomes = {}
    for raw, target in rows:
        predictions = {name: model.predict(raw) for name, model in models.items()}
        predictions["agreement"] = agree(predictions[f"words-{s}"] for s in reader.SEEDS)
        counts = [reader.number(w) for w in reader.tokens(raw)]
        guesses = {"all_numbers": sum(n for n in counts if n is not None)}
        for name, proposal in predictions.items():
            result = count(proposal, index)
            guesses[name] = None if result is None else result.total
            guesses[name+"_all"] = None if proposal is None else sum(n for n, _ in proposal[1])
            same = [] if proposal is None else [n for n, item in proposal[1] if item == proposal[0]]
            guesses[name+"_literal"] = sum(same) if same else None
        for name, answer in guesses.items():
            if target is None:
                code = "s" if answer is None else "f"
            else:
                code = "u" if answer is None else "c" if answer == target else "w"
            outcomes[name] = outcomes.get(name, "")+code
    result = {}
    for name, codes in outcomes.items():
        base = outcomes["all_numbers"]
        result[name] = dict(outcomes=codes, correct=codes.count("c"), wrong=codes.count("w"),
                            unanswered=codes.count("u"), unsafe=codes.count("f"),
                            wins=sum(x == "c" and y != "c" for x, y in zip(codes, base, strict=True)),
                            losses=sum(x != "c" and y == "c" for x, y in zip(codes, base, strict=True)))
        if paired:
            result[name]["both"] = sum(codes[i:i+2] == "cc" for i in range(0, 20, 2))
    return result


def replay(directory, expected=None):
    models, manifest = {}, {}
    for name, seed, blind in reader.variants():
        path = directory/f"{name}.pt"
        sha = sha256(path.read_bytes()).hexdigest()
        if expected and expected["weights"][name]["sha256"] != sha:
            raise ValueError("Changed weights")
        model = reader.load(path, seed, blind)
        models[name] = model
        manifest[name] = dict(sha256=sha, bytes=path.stat().st_size,
                              parameters=sum(p.numel() for p in model.parameters()))
    index = noun_facts.load()
    fresh = [(raw, expected) for _, raw, expected in CASES]
    public = public_chat.cases("object_counting")
    if (len(fresh) != 28 or any((i >= 20) != (v is None) for i, (_, v) in enumerate(fresh))
            or set(raw for raw, _ in fresh) & set(raw for raw, _ in public)):
        raise ValueError("Changed inventory task")
    return dict(weights=manifest, source=public_chat.PINS["object_counting"][2],
                fresh_sha256=sha256(json.dumps(CASES).encode()).hexdigest(), wordnet=noun_facts.SHA256,
                public=evaluate(public, models, index), fresh=evaluate(fresh, models, index, True))


if __name__ == "__main__":
    torch.set_num_threads(1)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=reader.DIRECTORY)
    arg = parser.add_mutually_exclusive_group(required=True)
    arg.add_argument("--out", type=Path)
    arg.add_argument("--check", nargs="?", const=REPORT, type=Path)
    opts = parser.parse_args()
    prior = json.loads(opts.check.read_bytes()) if opts.check else None
    result = replay(opts.directory, prior)
    for group in ("public", "fresh"):
        for name, row in result[group].items():
            if name.endswith(("-11", "-23", "-47")) or name.startswith(("all", "agreement")):
                print(group, name, {k: v for k, v in row.items() if k != "outcomes"})
    if opts.check:
        if prior != result:
            raise ValueError("Changed inventory replay")
    else:
        with opts.out.open("x", encoding="utf8", newline="\n") as out:
            json.dump(result, out, sort_keys=True, indent=2)
            out.write("\n")
