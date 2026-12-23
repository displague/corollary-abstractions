"""Observe unmodified Chat sessions with no labels. See TURN-PROGRAMS.md."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import turn_reader as reader
from turn_reader import trial, fit
from inquiry_capture import plain, grade, previous, old, capture, session


INPUT = "acc2d1a54281eeb5a38657be9af9696e4a0e767063628cd101293d815a48e8f0"
READERS = ("plain", "frozen", "overlap", "source", "add", "inferred", "turn",
           *fit.ARMS, *reader.SINGLES, "typed", "guarded")


def histories():
    rows = old.pinned("turn_blind.json", INPUT)
    previous_rows = [*trial.histories(), *previous.schedule()]
    if (len(rows) != 48 or len(set(map(tuple, rows))) != 48
            or any(not 2 <= len(r) <= 5 or not all(t.strip() for t in r) for r in rows)
            or any(a[:-1] != b[:-1] for a, b in zip(rows[::2], rows[1::2], strict=True))
            or len({tuple(r[:-1]) for r in rows}) != 24
            or set(map(tuple, rows)).intersection(map(tuple, previous_rows))):
        raise ValueError("Expected 24 distinct same-history pairs")
    return rows


def build():
    options, setup = reader.compose()
    start = perf_counter_ns()
    chats = {k: reader.factory(v) for k, v in options.items()}
    chats["plain"] = reader.factory()
    if set(chats) != set(READERS):
        raise ValueError("Different method roster")
    for instance in chats.values():
        instance._load()
        instance.problems._models()
        if instance.reader != "loaded" or instance.problems.status != "loaded" or instance.profile != "reuse":
            raise ValueError("Different profile")
        instance.reply(trial.loss.whole_chat.QUESTION)
    return chats, options, dict(**setup, warmup_ms=(perf_counter_ns()-start)/1e6)


def run():
    rows = histories()
    chats, options, setup = build()
    panels = {a: options[a].infer for a in fit.ARMS}
    before = {a: (v.calls, v.fallbacks) for a, v in panels.items()}
    runs = {}
    for mode, schedule in (("split", rows), ("removed", [[h[-1]] for h in rows])):
        arms = {k: [] for k in READERS}
        for i, lines in enumerate(schedule):
            j = i % len(READERS)
            for name in READERS[j:]+READERS[:j]:
                arms[name].append(session(chats[name], lines))
        capture.equal_runs(arms["full"], arms["typed"])
        if any(a["decisions"] != b["decisions"] for a, b in zip(arms["full"], arms["typed"], strict=True)):
            raise ValueError("Different program choices")
        runs[mode] = arms
    counts = {a: dict(calls=v.calls-before[a][0], retries=v.fallbacks-before[a][1])
              for a, v in panels.items()}
    for i, lines in enumerate(rows):
        for erase in (False, True):
            actual = runs["removed" if erase else "split"]["full"][i]
            if previous.environment(chats["full"], lines, erase=erase) != (
                    actual["replies"][-1], actual["basis"], actual["traces"][-1]):
                raise ValueError("Reset or changed assistant text altered evidence")
    return dict(inputs=INPUT, fits=reader.PIN, runs=runs, setup=setup,
                interventions=len(rows), panel_totals=counts)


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
            fn = trial.anonymous if args.action == "anonymous" else grade.trial.digest
            result = fn(*grade.trial.load(args.folder))
        print(json.dumps(result, sort_keys=True, indent=2 if args.action == "anonymous" else None))
