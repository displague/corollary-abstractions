"""Evaluate the preselected reader, controls and reference implementations offline."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

import count_source as source
import inventory_loss as loss
import inventory_panels as panels
from owner_choice import plain

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import count_source_reference as reference, inventory_reference


def load():
    cpu, fast, setup = panels.build("masked")
    start = perf_counter_ns()
    index = loss.noun_facts.load()
    setup["index_ms"] = (perf_counter_ns()-start)/1e6
    policies = {k: source.Policy(k, () if k == "symbolic" else fast, index) for k in source.ARMS}
    policies["torch"] = source.Policy("selected", cpu, index)
    return policies, setup, fast


def session(chat, lines):
    chat.reply("reset")
    if not loss.whole_chat.cleared(chat) or chat.local or chat.scale.assist:
        raise ValueError("Expected a clean offline session")
    replies, traces = [], []
    start = perf_counter_ns()
    for line in lines:
        replies.append(chat.reply(line))
        traces.append(chat.candidate.trace if chat.candidate else None)
    elapsed = perf_counter_ns()-start
    return dict(replies=replies, traces=traces, basis=chat.basis, ns=elapsed, input=reference.digest(lines))


def equal_runs(left, right):
    if any(dict(a, ns=None) != dict(b, ns=None) for a, b in zip(left, right, strict=True)):
        raise ValueError("Rust changed a transcript, source or path")


def capture(pairs):
    policies, setup, fast = load()
    chats = {k: source.factory(v) for k, v in dict(plain=None, **policies).items()}
    for chat in chats.values():
        chat._load()
        chat.problems._models()
        if chat.profile != "reuse" or chat.reader != "loaded" or chat.problems.status != "loaded":
            raise ValueError("Missing default readers or wrong profile")
        chat.reply(loss.whole_chat.QUESTION)
    arms = tuple(chats)
    runs = {}
    for mode, schedule in schedules(pairs).items():
        sessions = {k: [] for k in arms}
        for i, lines in enumerate(schedule):
            start = i % len(arms)
            for name in arms[start:]+arms[:start]:
                sessions[name].append(session(chats[name], lines))
        equal_runs(sessions["selected"], sessions["torch"])
        runs[mode] = sessions
    return dict(runs=runs, setup=setup, fits=panels.PINS["masked"],
                usage=[dict(seed=m.seed, calls=m.calls, retries=m.fallbacks) for m in fast])


def schedules(pairs):
    return dict(split=pairs, joined=[(" ".join(pair),) for pair in pairs],
                removed=[(q,) for _, q in pairs])


def retention(arm):
    policies, setup, fast = load()
    policy = policies[arm]
    chat = source.factory(policy)
    old = {name: session(chat, [question]) for name, question, _ in loss.CASES}
    public = loss.role_session._run(policy, source.factory, loss.whole_chat)
    return dict(arm=arm, fits=panels.PINS["masked"], setup=setup, public=public,
                usage=[dict(seed=m.seed, calls=m.calls, retries=m.fallbacks) for m in fast],
                older={k: dict(digest=loss.role_session._digest(dict(v, ns=None)),
                               number=str(loss.public_chat.extract(v["replies"][0])))
                       for k, v in old.items()})


def pairs(path):
    rows = json.loads(path.read_bytes())
    if ([r["id"] for r in rows] != list(range(1, 25))
            or any(set(r) != {"id", "scene", "questions"} or not r["scene"].strip()
                   or len(r["questions"]) != (2 if r["id"] <= 12 else 1) for r in rows)):
        raise ValueError("Unexpected writer format")
    result = [(r["scene"], q) for r in rows for q in r["questions"]]
    if len(set(result)) != 36 or any(not q.strip() for _, q in result):
        raise ValueError("Repeated or empty prompt")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["opened", "fresh", "pairs", "torch", *source.ARMS])
    parser.add_argument("file", type=Path, nargs="?")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        if args.mode == "opened":
            output = capture(inventory_reference.schedule())
        elif args.mode in ("fresh", "pairs"):
            output = pairs(args.file)
            if args.mode == "fresh":
                output = capture(output)
        else:
            output = retention(args.mode)
        print(json.dumps(output, indent=2, sort_keys=True))
