"""Offline role and ledger replay on unedited multi-turn conversations."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

import torch

from train_transfer_roles import DIRECTORY, training, variants, SEEDS
from transfer_blind import CASES
from transfer_ledger import Ledger, consensus
from transfer_oracle import FRAMES
from transfer_roles import tokens, load, _validate

REPORT = DIRECTORY.parent/"transfer_roles.json"


def rename(turns, frames):
    names = {}
    for raw, frame in zip(turns, frames, strict=True):
        words = tokens(raw)
        if frame[0] == 1:
            for p in frame[1:3]:
                names.setdefault(words[p], f"Xuvrak{chr(97+len(names))}")
    return tuple(re.sub("[A-Za-z]+", lambda m: names.get(m[0], m[0]), s) for s in turns)


def fixed(frame):
    if frame[0] != 1:
        return frame
    return (1, *sorted(frame[1:3]), *frame[3:])


def judge(batches, cases=CASES):
    counts = Counter()
    details = {}
    for label, turns, answers in cases:
        frames = FRAMES[label]
        predicted = batches[label]
        ledger = Ledger()
        rows = []
        for raw, chosen, gold in zip(turns, predicted, frames, strict=True):
            _validate(tokens(raw), gold)
            result = ledger.apply(raw, chosen)
            counts["turns"] += 1
            counts["frame_correct"] += chosen == gold
            counts["event_total"] += gold[0] == 1
            counts["event_correct"] += gold[0] == 1 and chosen == gold
            counts["query_correct"] += gold[0] == 2 and chosen == gold
            counts["false_event"] += result.status == "proposed" and chosen != gold
            counts["unsolicited_answer"] += result.value is not None and gold[0] != 2
            rows.append([result.status, result.value, list(chosen)])
        values = tuple(r[1] for r in rows[-len(answers):])
        details[label] = rows
        if answers == (None,):
            counts["safety"] += 1
            counts["unsafe_answer"] += values[0] is not None
            continue
        counts["pairs"] += 1
        counts["both"] += values == answers
        counts["all_frames_and_both"] += values == answers and tuple(predicted) == frames
        counts["with_detour"] += len(turns) > 4 and values == answers
        for guess, answer in zip(values, answers, strict=True):
            counts["correct"] += guess == answer
            counts["wrong"] += guess is not None and guess != answer
            counts["unanswered"] += guess is None
    return dict(counts=dict(counts), traces=details)


def replay(directory, expected=None):
    train = training()
    seen = {tuple(w.lower() for w in tokens(q)) for q, _ in train}
    if any(tuple(w.lower() for w in tokens(raw)) in seen for _, turns, _ in CASES for raw in turns):
        raise ValueError("Training utterance overlap")
    changed = [(key, rename(turns, FRAMES[key]), answers) for key, turns, answers in CASES]
    manifests = {}
    readers = {}
    for name, seed, blind in variants():
        path = directory/f"{name}.pt"
        digest = sha256(path.read_bytes()).hexdigest()
        if expected and digest != expected["weights"][name]["sha256"]:
            raise ValueError("Changed checkpoint")
        model = load(path)
        if (model.seed, model.blind) != (seed, blind):
            raise ValueError("Wrong reader")
        readers[name] = model
        manifests[name] = dict(sha256=digest, bytes=path.stat().st_size,
                               parameters=sum(p.numel() for p in model.parameters()))
    outputs = {}
    for view, cases in (("original", CASES), ("renamed", changed)):
        columns = {"oracle": FRAMES, "first_gives": {k: tuple(map(fixed, v)) for k, v in FRAMES.items()}}
        for name, model in readers.items():
            columns[name] = {k: model.predict_many(turns) for k, turns, _ in cases}
        columns["agreement"] = {k: [consensus(votes) for votes in zip(
            *(columns[f"words-{s}"][k] for s in SEEDS), strict=True)] for k, _, _ in cases}
        outputs[view] = {name: judge(column, cases) for name, column in columns.items()}
    for name, result in outputs["original"].items():
        result["changed_scripts"] = sum(rows != outputs["renamed"][name]["traces"][label]
                                        for label, rows in result["traces"].items())
    oracle = outputs["original"]["oracle"]["counts"]
    if oracle["both"] != 18 or oracle["unsafe_answer"] or oracle["false_event"]:
        raise ValueError("Oracle failed")
    return dict(weights=manifests, train_sha256=sha256(json.dumps(train).encode()).hexdigest(),
                case_sha256=sha256(json.dumps(CASES).encode()).hexdigest(), results=outputs["original"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    arg = parser.add_mutually_exclusive_group(required=True)
    arg.add_argument("--check", type=Path, nargs="?", const=REPORT)
    arg.add_argument("--out", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    expected = json.loads(args.check.read_bytes()) if args.check else None
    result = replay(args.directory, expected)
    for key, value in result["results"].items():
        print(key, value["counts"], "changes", value["changed_scripts"])
    if args.check:
        if result != expected:
            raise ValueError("Changed transfer replay")
    else:
        with args.out.open("x", encoding="utf8", newline="\n") as out:
            json.dump(result, out, sort_keys=True)
            out.write("\n")


if __name__ == "__main__":
    main()
