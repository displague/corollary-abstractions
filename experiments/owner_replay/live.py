"""Collect unprompted sessions before opening any key. See LIVE.md."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments.owner_choice import plain
from . import in_chat, repair_chat as replay, repair_trial as trial, reserve

INPUTS = "bab8231710d857c942a94140a1333e557c437be1509b21ac32f2f55907722855"
ARMS = ("plain", "reserve", "original", "augmented", "guarded")


def read(filename, pin):
    raw = Path(__file__).with_name(filename).read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != pin:
        raise ValueError(f"Changed {filename}")
    return json.loads(raw)


def schedule(rows=None):
    if rows is None:
        rows = read("live_blind.json", INPUTS)
    if [r["id"] for r in rows] != list(range(1, 17)):
        raise ValueError("Unexpected population")
    for r in rows:
        if (set(r) != {"id", "facts", "questions", "a", "b"}
                or len(r["questions"]) != 2 or len(r["facts"]) != 2
                or trial.amount(r["a"]) != trial.amount(r["b"])
                or len({trial.amount(s) for s in (*r["facts"], r["a"])}) != 3):
            raise ValueError("Invalid live test")
        for facts in (r["facts"], r["facts"][::-1]):
            for branch in ("a", "b"):
                for q in r["questions"]:
                    yield (*facts, r[branch], q)


def dialogue(generate, inputs):
    turns = []
    answers = []
    for text in inputs:
        turns.append(dict(role="user", content=text))
        (reply, cut), = generate([turns])
        turns.append(dict(role="assistant", content=reply))
        answers.append((reply, cut))
    return answers


def capture(generate, lines):
    start = perf_counter_ns()
    replies = generate(lines)
    elapsed = perf_counter_ns() - start
    if len(replies) != len(lines) or any(type(s) is not str or type(t) is not bool for s, t in replies):
        raise ValueError("Incomplete responses")
    return dict(ns=elapsed, replies=replies)


def reference(*, rows=None, prompts=None):
    from experiments import long_reference
    files = long_reference.files()
    start = perf_counter_ns()
    generate, environment = long_reference.load()
    loaded = (perf_counter_ns()-start)/1e6
    torch.cuda.reset_peak_memory_stats()
    records = []
    for i, lines in enumerate(schedule(rows) if prompts is None else prompts, 1):
        records.append(capture(lambda x: dialogue(generate, x), lines))
        if i % 8 == 0:
            print(i, file=sys.stderr, flush=True)
    return dict(files=files, system=environment, setup_ms=round(loaded, 4),
                gpu_peak_allocated=torch.cuda.max_memory_allocated(), methods=dict(reference=records))


def candidate_set():
    from dialogue import Chat
    prior = trial.prior
    name = "both-words-ordinary"
    word = prior.fit.Predictor((prior.RESULTS/"commitments"/(name+".pt")).read_bytes(), name,
                               prior.verify()["weights"][name], None)
    reader = replay.support.Reader(reserve.scope_sparse.Sparse())
    ledger, files = trial.verify()
    original = replay.fit.load("words", files["words"], ledger["weights"]["words"], None)
    extra = replay.augmented()
    return dict(plain=Chat(),
                reserve=Chat(candidate=reserve.Reserve(reader, identify=replay.Together(), endorsed=word)),
                original=Chat(candidate=replay.Revision(reader, original, word)),
                augmented=Chat(candidate=replay.Revision(reader, extra, word)),
                guarded=Chat(candidate=replay.Revision(reader, extra, word, require_both=True)))


def chats():
    import expression_engine
    from experiments import public_chat
    if public_chat.files("default") != json.loads(
            (public_chat.WEIGHTS/"public_default.json").read_bytes())["checkpoints"]:
        raise ValueError("Changed release weights")
    start = perf_counter_ns()
    all_chats = candidate_set()
    for c in all_chats.values():
        c._load()
        c.problems._models()
        if c.reader != "loaded" or c.problems.status != "loaded" or c.profile != "reuse":
            raise ValueError("Missing default reader")
    loaded = (perf_counter_ns()-start)/1e6
    records = {k: [] for k in ARMS}
    for i, lines in enumerate(schedule()):
        k = i % len(ARMS)
        for mode in ARMS[k:]+ARMS[:k]:
            chat = all_chats[mode]
            records[mode].append(capture(lambda seq: [(in_chat.message(chat, s)[0], False)
                                                       for s in seq], lines))
            in_chat.reset(chat)
    return dict(methods=records, setup_ms=round(loaded, 4), expressions=expression_engine.backend(),
                **replay.provenance("public"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("reference", "chats"))
    args = ap.parse_args()
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        if args.mode == "reference":
            result = reference()
        else:
            with patch.object(sys, "path", [str(replay.fit.ROOT.parent), *sys.path]):
                result = chats()
    print(json.dumps(dict(inputs=INPUTS, **result), ensure_ascii=True))
