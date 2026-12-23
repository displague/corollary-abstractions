"""Blind evaluation of frozen controls. No access to grading files."""
import argparse
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from event_replay import chat, capture, grade, loss, old, plain, session


INPUT = "a176b05d43601f6ac76fe4a08364534a99c0312614a7b822c57cd60e3b607c92"
READERS = ("plain", "symbolic", *chat.ARMS)


def pairs():
    rows = old.pinned("event_blind.json", INPUT)
    if [r["id"] for r in rows] != list(range(1, 13)) or any(len(r["conversations"]) != 2 for r in rows):
        raise ValueError("Expected twelve paired conversations")
    return [p for r in rows for p in r["conversations"]]


def run(schedule_pairs=None, *, extra=False, pin=INPUT):
    methods, setup = chat.methods(chat.typed.expression_engine.BINARY)
    if extra:
        methods.update(chat.comparisons(methods))
    names = (*READERS, *chat.FOLLOWUP) if extra else READERS
    chats = {k: chat.factory(v) for k, v in methods.items()}
    chats["plain"] = chat.factory()
    chats["symbolic"] = chat.typed.source.factory(capture.load()[0]["symbolic"])
    for reader in chats.values():
        reader._load()
        reader.problems._models()
        if reader.profile != "reuse" or reader.reader != "loaded" or reader.problems.status != "loaded":
            raise ValueError("Missing frozen readers")
        reader.reply(loss.whole_chat.QUESTION)
    runs = {}
    for mode, schedule in capture.schedules(schedule_pairs if schedule_pairs is not None else pairs()).items():
        systems = {k: [] for k in names}
        for i, lines in enumerate(schedule):
            j = i % len(names)
            for name in names[j:]+names[:j]:
                systems[name].append(session(chats[name], lines))
        for name in ("torch", *chat.BACKENDS):
            capture.equal_runs(systems["joint"], systems[name])
        runs[mode] = systems
    return dict(runs=runs, setup=setup, fits=chat.model.PIN, inputs=pin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pairs", "run", "anonymous", "digest"))
    parser.add_argument("directory", type=Path, nargs="?")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        if args.action == "run":
            result = run()
        elif args.action == "pairs":
            result = pairs()
        else:
            method = grade.trial.anonymous if args.action == "anonymous" else grade.trial.digest
            result = method(*grade.trial.load(args.directory))
        print(json.dumps(result, sort_keys=True, indent=2 if args.action == "anonymous" else None))
