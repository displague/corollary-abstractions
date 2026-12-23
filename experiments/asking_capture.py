"""Freeze numerical decisions and complete replies for a new writer before opening keys."""
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_reader as reader
import asking_replay as opened
from asking_replay import chat, trial, score, public
from asking_fit import digest
from turn_score import old


INPUT = "16790d6df7e2d851c97f7ee87fb63e9cd4b2dfdf6198e03b2f9115612a1fd036"
NAMES = ("plain", "always", "position", "punctuation", "ordered", "bag", "generated", "typed", *reader.SINGLES)


def histories():
    data = old.pinned("asking_blind.json", INPUT)
    if (len(data) != 48 or any(len(lines) != 2 or any(not m.strip() for m in lines) for lines in data)
            or len(set(map(tuple, data))) != 48 or set(map(tuple, data)) & set(map(tuple, score.capture.histories()))):
        raise ValueError("Malformed or duplicate history")
    for j, (a, b) in enumerate(zip(data[::2], data[1::2], strict=True)):
        k = int(j >= 8)
        if (a[1-k] != b[1-k] or a[k] == b[k] or ("?" in a[k]) != ("?" in b[k])
                or a[k][-1] not in ".?" or a[k][-1] != b[k][-1]):
            raise ValueError("Different controls")
    if sum(data[2*j][int(j >= 8)].endswith("?") for j in range(24)) != 12:
        raise ValueError("Unbalanced punctuation")
    return data


def run():
    data = histories()
    methods, setup = opened.reader.compose()
    full = methods["full"]
    models, extra = reader.compose(full)
    policies = dict(opened.controls(full), **models, plain=None)
    chats = {k: chat.factory(policies[k]) for k in NAMES}
    for c in chats.values():
        c._load()
        c.problems._models()
        if c.problems.status != "loaded" or c.reader != "loaded":
            raise ValueError("Missing configured readers")
        c.reply(opened.SUITE.QUESTION)
    runs = {name: [] for name in chats}
    before = {arm: (models[arm].decide.voters.calls, models[arm].decide.voters.fallbacks)
              for arm in reader.fit.ARMS}
    for i, lines in enumerate(data):
        j = i % len(NAMES)
        for name in NAMES[j:]+NAMES[:j]:
            c = chats[name]
            row = trial.session(c, lines)
            if name != "plain":
                row["paths"] = c.paths
            runs[name].append(row)
        if dict(runs["ordered"][-1], ns=0) != dict(runs["typed"][-1], ns=0):
            raise ValueError("Native decision or reply drift")
    counters = {}
    for arm, (start, retries) in before.items():
        panel = models[arm].decide.voters
        calls = panel.calls-start
        expected = sum("ask" in event for name, p in models.items() if p.decide.voters is panel
                       for row in runs[name] for event in row["paths"])
        if expected != calls or not 0 <= panel.fallbacks-retries < calls:
            raise ValueError("Incomplete native execution")
        counters[arm] = [calls, panel.fallbacks-retries]
    isolated = {}
    for name in NAMES[1:]:
        isolated[name] = [policies[name].decide(raw, bool(j)) for lines in data for j, raw in enumerate(lines)]
        if any("ask" in event and event["ask"] != vote for vote, event in zip(
                isolated[name], (e for row in runs[name] for e in row["paths"]), strict=True)):
            raise ValueError("Inconsistent intent")
    if isolated["ordered"] != isolated["typed"] or any(p.decide.skipped for p in models.values()):
        raise ValueError("Uncovered or different isolated decision")
    return dict(inputs=INPUT, fits=reader.PIN, runs=runs, isolated=isolated, counters=counters,
                setup=dict(**setup, request=extra))


def load(folder):
    return [json.loads((folder/f"{name}.json").read_bytes()) for name in ("dialog", "shared", "wait")]


def seal(data, shared, wait):
    runs = {name: [dict(row, ns=None) for row in rows] for name, rows in data["runs"].items()}
    return digest([dict(data, runs=runs, setup=None), score.scoring.supplement(shared),
                   score.scoring.supplement(wait)])


def anonymous(data, shared, wait):
    groups = [*data["runs"].values(), shared["records"], wait["records"]]
    unique = {reply for rows in groups for row in rows for reply in row["replies"]}
    return [dict(id=old.code(s), answer=s) for s in sorted(unique, key=old.code)]


if __name__ == "__main__":
    torch.set_num_threads(1)
    with trial.plain.offline(), torch.inference_mode():
        if len(sys.argv) == 1:
            result = run()
        else:
            args = load(Path(sys.argv[1]))
            result = {"seal": seal, "anonymous": anonymous}[sys.argv[2]](*args)
        print(json.dumps(result, sort_keys=True, indent=2))
