"""Guard the Rust forward pass over real sessions, alternating paired timings."""
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_native
import portion_score as grade
import query_capture as experiment
from query_capture import cap, chat


def backends(session):
    arithmetic = session.policy.original.base.arithmetic
    if (chat.expression_engine.backend() != "rust" or session.problems.native is None
            or not isinstance(arithmetic, chat.program_native.Guarded) or arithmetic.native.fallbacks):
        raise ValueError("Requalify expressions, quantity and program scoring before timing")


def replay(session, histories):
    backends(session)
    start = perf_counter_ns()
    rows = [cap.history(session, lines) for lines in histories]
    end = perf_counter_ns()
    backends(session)
    return chat.fit.digest(grade.stable(rows)), dict(
        wall_ms=(end-start)/1e6, replies_ms=sum(r["ns"] for r in rows)/1e6,
        median_ms=median(r["ns"] for r in rows)/1e6)


def compare(candidate, schedules, library):
    start = perf_counter_ns()
    native = portion_native.Guarded(candidate.panel, library)
    setup = (perf_counter_ns()-start)/1e6
    arms = {"torch": candidate, "rust": replace(candidate, panel=native)}
    sessions = {k: chat.factory(p) for k, p in arms.items()}
    for session in sessions.values():
        session._load()
        session.problems._models()
        session.reply(cap.suite.QUESTION)
        if session.reader != "loaded" or session.problems.status != "loaded":
            raise ValueError("Missing models")
    histories = [lines for rows in schedules.values() for lines in rows]
    expected, _ = replay(sessions["torch"], histories)
    actual, _ = replay(sessions["rust"], histories)
    if actual != expected or not native.calls or native.failures:
        raise ValueError("Changed answers, state or path during audit")
    audit = dict(calls=native.calls, retries=native.retries, max_errors=native.errors)
    native.audit = False
    rounds = []
    for step in (1, -1, -1, 1):
        order = list(arms)[::step]
        calls, retries = native.calls, native.retries
        result = {}
        for name in order:
            digest, result[name] = replay(sessions[name], histories)
            if digest != expected:
                raise ValueError("Timing changed responses")
        rounds.append(dict(order=order, **result, calls=native.calls-calls, retries=native.retries-retries))
    if native.failures or any(r["calls"] <= r["retries"] or r["calls"] != rounds[0]["calls"] for r in rounds):
        raise ValueError("Unexpected retry or fallback")
    medians = {name: {k: median(r[name][k] for r in rounds) for k in rounds[0][name]} for name in arms}
    return dict(histories=len(histories), turns=sum(map(len, histories)), audit=audit,
                qualification=native.qualification, backends=["expression", "quantity", "program"],
                sessions_sha256=expected, setup_ms=setup, packed_bytes=native.bytes,
                rounds=rounds, medians=medians, failures=native.failures)


def run():
    policies = experiment.policies()
    library = chat.expression_engine.BINARY
    schedules = experiment.schedules()
    results = {k: compare(policies[k], schedules, library) for k in ("previous", "ordered", "blind")}
    return dict(results=results, fit=experiment.FIT, inputs=experiment.INPUT,
                torch=str(torch.__version__), threads=torch.get_num_threads(),
                library_sha256=sha256(library.read_bytes()).hexdigest())


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), chat.ref.replay.trial.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
