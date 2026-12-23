"""Label-free captures for TYPED-REQUEST.md. Keep references and grading separate."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from typed_replay import ROOT, ROLE, capture, loss, old, plain, typed
from owner_choice.report import timing


INPUT = "ecf7dcea016e038a39ad258ebf5ee0880f096250d817046acf046afab6ec46cb"
READERS = ("plain", "symbolic", "adjacent", *typed.ARMS)


def pairs():
    rows = old.pinned("typed_blind.json", INPUT)
    if [r["id"] for r in rows] != list(range(1, 13)) or any(len(r["conversations"]) != 2 for r in rows):
        raise ValueError("Expected twelve pairs")
    return [p for r in rows for p in r["conversations"]]


def build():
    start = perf_counter_ns()
    policies, _, _ = capture.load()
    models = typed.models()
    base = perf_counter_ns()
    chats = dict(plain=typed.factory(), symbolic=typed.source.factory(policies["symbolic"]),
                 adjacent=typed.source.factory(policies["selected"]))
    for arm in typed.ARMS:
        chats[arm] = typed.factory(typed.build(arm, models, policies["selected"]))
    make = perf_counter_ns()
    for chat in chats.values():
        chat._load()
        chat.problems._models()
        if chat.profile != "reuse" or chat.reader != "loaded" or chat.problems.status != "loaded":
            raise ValueError("Wrong offline profile")
        chat.reply(loss.whole_chat.QUESTION)
    return chats, dict(shared_ms=(base-start)/1e6, readers_ms=(make-base)/1e6,
                       warmup_ms=(perf_counter_ns()-make)/1e6)


def run():
    chats, setup = build()
    runs = {}
    for mode, schedule in capture.schedules(pairs()).items():
        sessions = {k: [] for k in READERS}
        for i, lines in enumerate(schedule):
            start = i % len(READERS)
            for name in READERS[start:]+READERS[:start]:
                sessions[name].append(capture.session(chats[name], lines))
        capture.equal_runs(sessions["words"], sessions["torch"])
        capture.equal_runs(sessions["scope"], sessions["scope_torch"])
        runs[mode] = sessions
    return dict(runs=runs, setup=setup, fits=typed.PIN, inputs=INPUT)


def load(folder):
    return [json.loads((folder/(file+".json")).read_text(encoding="utf-8-sig"))
            for file in ("dialog", "shared", "numeric")]


def phases(folder):
    """Supplement whole-session clocks, validating the same replies and traces."""
    prior = json.loads((folder/"dialog.json").read_bytes())["runs"]["split"]
    chats, setup = build()
    durations = {name: [] for name in READERS}
    for i, lines in enumerate(pairs()):
        start = i % len(READERS)
        for name in READERS[start:]+READERS[:start]:
            chat = chats[name]
            chat.reply("reset")
            if not loss.whole_chat.cleared(chat) or chat.local or chat.scale.assist:
                raise ValueError("Unclean timing run")
            first = perf_counter_ns()
            a = chat.reply(lines[0])
            middle = perf_counter_ns()
            trace = chat.candidate.trace if chat.candidate else None
            again = perf_counter_ns()
            b = chat.reply(lines[1])
            end = perf_counter_ns()
            row = dict(input=capture.reference.digest(lines), replies=[a, b], basis=chat.basis,
                       traces=[trace, chat.candidate.trace if chat.candidate else None])
            capture.equal_runs([json.loads(json.dumps(row))], [prior[name][i]])
            durations[name].append((middle-first, end-again))
    return dict(setup=setup, digest=ROLE._digest({name: [dict(r, ns=None) for r in group]
                                                 for name, group in prior.items()}),
                phases={name: {part: timing([dict(ns=row[i]) for row in group])
                               for i, part in enumerate(("first", "final"))}
                        for name, group in durations.items()})


def anonymous(data, shared, numeric):
    answers = {answer for sessions in data["runs"].values() for rows in sessions.values()
               for row in rows for answer in row["replies"]}
    answers.update(answer for ref in (shared, numeric) for r in ref["records"]
                   for answer, cut in zip(r["replies"], r["cuts"], strict=True) if not cut)
    return [dict(id=old.code(s), answer=s) for s in sorted(answers, key=old.code)]


def digest(data, shared, numeric):
    return ROLE._digest([{mode: {name: [dict(r, ns=None) for r in rows] for name, rows in arms.items()}
                          for mode, arms in data["runs"].items()},
                         *[[(r["input"], r["replies"], r["cuts"]) for r in ref["records"]]
                           for ref in (shared, numeric)]])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pairs", "run", "anonymous", "digest", "phases"))
    parser.add_argument("directory", type=Path, nargs="?")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        if args.action == "run":
            result = run()
        elif args.action == "phases":
            result = phases(args.directory)
        elif args.action == "pairs":
            result = pairs()
        else:
            result = (anonymous if args.action == "anonymous" else digest)(*load(args.directory))
        print(json.dumps(result, sort_keys=True, indent=2 if args.action in ("anonymous", "phases") else None))
