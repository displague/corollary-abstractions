"""Capture complete session state and replies before loading any portion key."""
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_chat as chat
import portion_loss as opened
from portion_loss import whole_chat as suite
from experiments.count_source_reference import digest


INPUT = "2b1b6253d1a3196cc0ede7f9a3e46ca232dd2804819ce137a3f7e3fe85556501"
HERE = Path(__file__).resolve().parent


def pinned(path, pin):
    raw = path.read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != pin:
        raise ValueError("Changed schedule or keys")
    return json.loads(raw)


def known():
    return dict(original=[opened.ORIGINAL],
                allocations=[(opened.RECIPE, line, opened.QUESTION) for _, _, _, line in opened.allocations()],
                revisions=[lines for _, _, lines in opened.revisions()],
                edits=[(opened.RECIPE, line) for line, _, _ in opened.EDITS])


def history(session, lines):
    session.reply("reset")
    if (not suite.cleared(session) or session.local or session.scale.assist
            or getattr(session.problems, "shares", {}) or getattr(session.problems, "focus", None)):
        raise ValueError("Invalid startup state")
    turns = []
    times = []
    for raw in lines:
        reply, ns = suite.turn(session, raw)
        times.append(ns)
        p = session.problems
        problem = p.problem
        shares = getattr(p, "shares", {})
        state = dict(shares={k: asdict(s) for k, s in shares.items()}, focus=getattr(p, "focus", None),
                     source=p.source, output=p.output, problem=asdict(problem) if problem else None)
        turns.append(dict(reply=reply, basis=session.basis, state=state, path=getattr(session, "path", {})))
    return dict(input=digest(lines), turns=turns, turn_ns=times, ns=sum(times))


def compare(policies, schedules, factory=chat.factory):
    start = perf_counter_ns()
    methods = dict(plain=None, **policies())
    ready = perf_counter_ns()
    sessions = {k: factory(v) for k, v in methods.items()}
    for c in sessions.values():
        c._load()
        c.problems._models()
        c.reply(suite.QUESTION)
        if c.profile != "reuse" or c.reader != "loaded" or c.problems.status != "loaded":
            raise ValueError("Expected all readers")
    warm = perf_counter_ns()
    results = {}
    names = tuple(sessions)
    for group, rows in schedules.items():
        result = results[group] = {name: [] for name in names}
        for i, lines in enumerate(rows):
            n = i % len(names)
            for name in names[n:]+names[:n]:
                result[name].append(history(sessions[name], lines))
    return dict(runs=results, policies_ms=(ready-start)/1e6, sessions_ms=(warm-ready)/1e6)


def run(directory=HERE):
    blind = pinned(directory/"portion_blind.json", INPUT)
    if len(blind) != 32 or sum(map(len, blind)) != 107:
        raise ValueError("Expected 32 histories and 107 turns")
    return dict(inputs=INPUT, fit=chat.PIN, **compare(chat.policies, dict(blind=blind, **known())))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (chat.ref.replay.trial.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
