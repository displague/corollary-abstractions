"""Freeze complete Chat replies and source traces separately from judging them."""
import argparse
import json
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments import public_chat
from experiments.owner_choice import learn, plain, report
from . import in_chat, live, live_score, observer, observer_model as model
from . import observer_reference as test, observer_retention

SINGLES = tuple(f"words-{seed}" for seed in learn.SEEDS)
ARMS = ("plain", "incumbent", "linked", "shape", "sparse", "overlap", "accept", "displaced", *SINGLES)


def make(models, sparse, arm):
    mode = "shape" if arm == "shape" else "words"
    keys = (arm,) if arm in SINGLES else tuple(f"{mode}-{seed}" for seed in learn.SEEDS)
    return observer.Candidate(model.Panel([models[k] for k in keys]), sparse,
                              arm if arm in observer.Candidate.variants else "linked")


def instrument(event):
    if event is None:
        return None
    return dict(index=event.index, act=event.act, kind=event.kind, count=event.count,
                owner=event.owner, observer=event.observer, listener=event.listener, box=event.box,
                evidence=[i for i, _ in event.evidence],
                **({"item": event.item} if hasattr(event, "item") else {}))


def state(chat):
    c = chat.candidate
    return dict(has_source=bool(chat.basis), selected=[instrument(f) for f in c.selected],
                addresses=vars(c.addresses) if c.addresses else None,
                lines=[instrument(f) for f in c.lines], heard=instrument(c.heard), index=c.index)


def batch(chat, lines, trace=False):
    turns = []
    observations = []
    for text in lines:
        before = chat.candidate.index if trace else None
        spoken, _ = in_chat.message(chat, text)
        turns.append((spoken, False))
        if trace:
            if chat.candidate.index == before:
                observations.append(None)
            else:
                observations.append(state(chat))
    return turns, observations


def reset(chat):
    in_chat.reset(chat)
    c = chat.candidate
    if isinstance(c, observer.Candidate) and (c.heard or c.selected or c.index or c.addresses):
        raise ValueError("Leaked observation")


def prepare(chat):
    chat._load()
    chat.problems._models()
    if chat.reader != "loaded" or chat.problems.status != "loaded" or chat.profile != "reuse":
        raise ValueError("Unloaded chat")


def capture_all(models, sparse, rows):
    from dialogue import Chat

    original = live.candidate_set()
    chats = dict(plain=original["plain"], incumbent=original["augmented"])
    for arm in ARMS[2:]:
        chats[arm] = Chat(candidate=make(models, sparse, arm))
    for c in chats.values():
        prepare(c)
    methods = {arm: [] for arm in ARMS}
    for i, lines in enumerate(live.schedule(rows)):
        start = i % len(ARMS)
        for name in ARMS[start:]+ARMS[:start]:
            chat = chats[name]
            record = live.capture(lambda seq: batch(chat, seq)[0], lines)
            reset(chat)
            methods[name].append(record)
    return methods


def inspect(models, sparse, rows, methods):
    from dialogue import Chat

    return {arm: inspect_chat(Chat(candidate=make(models, sparse, arm)), rows, methods[arm])[1]
            for arm in ARMS[2:]}


def inspect_chat(chat, rows, timed=None):
    prepare(chat)
    replies, entries = [], []
    for j, lines in enumerate(live.schedule(rows)):
        turns, events = batch(chat, lines, trace=True)
        if timed is not None and turns != timed[j]["replies"]:
            raise ValueError("Different tracing and timed replies")
        replies.append(turns)
        reset(chat)
        # For a given order the two alternatives have the same prefix.
        before = None
        if j % 4 < 2:
            first, prefix = batch(chat, (*lines[:2], lines[3]), trace=True)
            if prefix[:2] != events[:2] or first[:2] != turns[:2]:
                raise ValueError("Changed initial claims before asking")
            before = dict(spoken=first[-1][0], state=prefix[-1])
            reset(chat)
        entries.append(dict(events=events, before=before))
    return replies, entries


def compare(models, sparse, rows):
    """Compare Python with guarded execution on the same 128 full sessions."""
    from dialogue import Chat
    prompts = list(live.schedule(rows))
    unique = sorted({s for lines in prompts for s in lines})
    validation = {k: model.scope_native.compare(m, unique) for k, m in models.items()}
    paths = {"python": {k: m.reference for k, m in models.items()}, "rust": models}
    chats = {name: Chat(candidate=make(v, sparse, "linked")) for name, v in paths.items()}
    for chat in chats.values():
        prepare(chat)
    traces = {}
    for name, chat in chats.items():
        outputs = []
        for lines in prompts:
            turns, events = batch(chat, lines, trace=True)
            outputs.append([turns, events, chat.basis])
            reset(chat)
        traces[name] = live_score.digest(outputs)
    if traces["python"] != traces["rust"]:
        raise ValueError("Different results or state")
    timings = []
    for rotation in range(3):
        before = {k: (m.calls, m.fallbacks) for k, m in models.items()}
        data = {k: [] for k in chats}
        resets = {k: [] for k in chats}
        for i, lines in enumerate(prompts):
            for k in list(chats)[::(-1 if (i+rotation) % 2 else 1)]:
                chat = chats[k]
                data[k].append(live.capture(lambda seq: batch(chat, seq)[0], lines))
                t = perf_counter_ns()
                reset(chat)
                resets[k].append(dict(ns=perf_counter_ns()-t))
        if [x["replies"] for x in data["python"]] != [x["replies"] for x in data["rust"]]:
            raise ValueError("Reply drift")
        calls = sum(m.calls-before[k][0] for k, m in models.items())
        retries = sum(m.fallbacks-before[k][1] for k, m in models.items())
        if calls <= retries:
            raise ValueError("Missing native work")
        timings.append(dict(calls=calls, retries=retries, **{
            k: dict(session=report.timing(data[k]), reset=report.timing(resets[k])) for k in chats}))
    return dict(parity=validation, trace=traces["rust"], timings=timings)


def run(mode):
    import expression_engine
    weights = json.loads((public_chat.WEIGHTS/"public_default.json").read_bytes())["checkpoints"]
    if public_chat.files("default") != weights:
        raise ValueError("Different default models")
    start = perf_counter_ns()
    sparse = model.Sparse()
    split = perf_counter_ns()
    models = model.qualified()
    header = dict(ledger=model.PIN, python=sys.version.split()[0], torch=str(torch.__version__),
                  threads=torch.get_num_threads(), expressions=expression_engine.backend(),
                  sparse_ms=round((split-start)/1e6, 4), panel_ms=round((perf_counter_ns()-split)/1e6, 4))
    if mode == "retention":
        return dict(header=header, **observer_retention.run(lambda: make(models, sparse, "linked")))
    if mode == "profile":
        return dict(header=header, **compare(models, sparse, test.rows()))
    new = mode == "fresh"
    rows = test.rows() if new else live.read("live_blind.json", live.INPUTS)
    methods = capture_all(models, sparse, rows)
    return dict(inputs=test.INPUTS if new else live.INPUTS, header=header, methods=methods,
                traces=inspect(models, sparse, rows, methods))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("fresh", "previous", "profile", "retention"))
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(args.mode)))
