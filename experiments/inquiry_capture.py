"""Frozen offline sessions, with no key, task or reference supplied to Chat."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_reader as reader
import observation_capture as previous
from observation_capture import capture, grade, loss, old, plain
from inquiry_reader import chat


INPUT = "2b127c71f7bbdcefd00fc6ba9ee60ba0429cd3210a08c5da1d31e28d5b19c2e4"
READERS = ("plain", "overlap", "closed", "punctuation", "earlier", "project",
           *reader.fit.ARMS, *reader.SINGLES, "typed", "guarded", "novel", "echo",
           "earlier_linked", "frozen", "sum")


def histories():
    rows = old.pinned("inquiry_blind.json", INPUT)
    if (len(rows) != 40 or len(set(map(tuple, rows))) != 40
            or any(not 2 <= len(row) <= 5 or any(not s.strip() for s in row) for row in rows)
            or set(map(tuple, rows)).intersection(map(tuple, previous.schedule()))):
        raise ValueError("Incomplete or repeated writer")
    return rows


def build():
    models, setup = previous.methods()
    options, times = reader.compose(models)
    start = perf_counter_ns()
    chats = {k: chat.factory(v) for k, v in options.items()}
    chats["plain"] = chat.factory()
    if set(chats) != set(READERS):
        raise ValueError("Missing condition")
    for r in chats.values():
        r._load()
        r.problems._models()
        if r.profile != "reuse" or r.reader != "loaded" or r.problems.status != "loaded":
            raise ValueError("Incorrect profile")
        r.reply(loss.whole_chat.QUESTION)
    return chats, options, dict(**setup, **times, warmup_ms=(perf_counter_ns()-start)/1e6)


def session(r, lines):
    r.reply("reset")
    if not loss.whole_chat.cleared(r) or r.recent or r.local or r.scale.assist:
        raise ValueError("Unclean offline session")
    replies, traces, decisions = [], [], []
    start = perf_counter_ns()
    for line in lines:
        replies.append(r.reply(line))
        traces.append(r.candidate.trace if r.candidate else None)
        decisions.append(getattr(r.candidate, "decision", None))
    return dict(replies=replies, traces=traces, decisions=decisions, basis=r.basis,
                ns=perf_counter_ns()-start, input=capture.reference.digest(lines))


def run():
    rows = histories()
    chats, options, setup = build()
    runs = {}
    gates = {k: options[k].permit.vote for k in reader.fit.ARMS}
    before = {k: (v.calls, v.fallbacks) for k, v in gates.items()}
    for mode, schedule in (("split", rows), ("removed", [[r[-1]] for r in rows])):
        group = {k: [] for k in READERS}
        for i, lines in enumerate(schedule):
            j = i % len(READERS)
            for name in READERS[j:]+READERS[:j]:
                group[name].append(session(chats[name], lines))
        capture.equal_runs(group["ordered"], group["typed"])
        runs[mode] = group
    counters = {k: dict(calls=v.calls-before[k][0], retries=v.fallbacks-before[k][1],
                        probes=v.qualification_errors) for k, v in gates.items()}
    for i, lines in enumerate(rows):
        for erase in (False, True):
            row = runs["removed" if erase else "split"]["ordered"][i]
            check = previous.environment(chats["ordered"], lines, erase=erase)
            if check != (row["replies"][-1], row["basis"], row["traces"][-1]):
                raise ValueError("Assistant substitution or reset changed answer")
    return dict(inputs=INPUT, fits=reader.PIN, runs=runs, setup=setup,
                interventions=len(rows), native=counters)


def anonymous(data, shared, numeric):
    """Include all visible answers, including truncated generations."""
    def include(record):
        return dict(records=[dict(r, cuts=[False]*len(r["cuts"])) for r in record["records"]])
    return grade.trial.anonymous(data, include(shared), include(numeric))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "anonymous", "digest"))
    parser.add_argument("folder", nargs="?", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        if args.action == "run":
            result = run()
        else:
            fn = anonymous if args.action == "anonymous" else grade.trial.digest
            result = fn(*grade.trial.load(args.folder))
        print(json.dumps(result, sort_keys=True, indent=2 if args.action == "anonymous" else None))
