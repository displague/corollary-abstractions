"""Paired whole-replay timings for guarded ratio ranking at identical decisions."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import legal_native
import legal_reader as legal
import legal_score as score
import portion_retention as suite
from legal_capture import cap, chat, schedule, screen
from portion_score import stable


def measure(policy, groups, items):
    session = legal.factory(policy)
    session._load()
    session.problems._models()
    session.reply(cap.suite.QUESTION)
    start = perf_counter_ns()
    runs = suite.ref.histories(session, groups)
    split = perf_counter_ns()
    standalone = suite.replay.standalone(session, None, items)[2]
    public_done = perf_counter_ns()
    scripts = suite.ROLE._scripts(legal.factory, policy, suite.SUITE)
    end = perf_counter_ns()
    if policy.stats["failures"] or not policy.stats["openings"]:
        raise ValueError("Invalid or incomplete quantity inference")
    times = dict(prefix_ms=(split-start)/1e6, standalone_ms=(public_done-split)/1e6,
                 scripts_ms=(end-public_done)/1e6, replay_ms=(end-start)/1e6)
    evidence = dict(histories=chat.fit.digest(stable(runs)),
                    outputs=suite.ROLE._profile(standalone)["outputs_sha256"],
                    scripts=chat.fit.digest(scripts))
    return evidence, times


def run():
    base = chat.policies()["base"]
    groups = suite.program_cases.groups()
    items = {name: suite.PUBLIC.cases(name) for name in suite.PUBLIC.PINS}
    library = chat.expression_engine.BINARY
    rank = legal_native.Rank(library)
    # Compare every eligible decision against Torch before collecting timings.
    policy = legal.Proposal(base, Counter(), True, True, rank)
    expected, _ = measure(policy, groups, items)
    checked = dict(policy.stats)
    if (checked.get("audited") != checked["openings"] or not checked.get("ranked")
            or base.original.base.arithmetic.native.fallbacks):
        raise ValueError("Missing comparison or unexpected fallback")
    fresh = [[q] for q in schedule(cap.HERE)]
    policy.stats.clear()
    direct = cap.compare(lambda: dict(base=base, legal=policy), dict(blind=fresh, screen=screen()),
                         factory=legal.factory)
    opened = chat.fit.digest(stable(direct["runs"]))
    if (opened != "441041ef9c3f44b6d37c72897656233d9d57d06f4431acb1a26a9ce36e25bfbb"
            or expected["outputs"] != "52a81717b092d2bdccf8909d3eca35b7c85fc6383b4cda69ac0997fa0471aa2b"):
        raise ValueError("Changed saved answers or state")
    arms = dict(reference=None, native=rank)
    rounds = []
    for step in (1, -1, -1, 1):
        order = list(arms)[::step]
        row = dict(order=order)
        for name in order:
            candidate = legal.Proposal(base, Counter(), False, True, arms[name])
            evidence, times = measure(candidate, groups, items)
            if evidence != expected or candidate.stats["openings"] != checked["openings"]:
                raise ValueError("Changed replay")
            row[name] = dict(**times, stats=candidate.stats)
        rounds.append(row)
        print(len(rounds), file=sys.stderr, flush=True)
    if base.original.base.arithmetic.native.fallbacks:
        raise ValueError("Changed program backend")
    summary = {name: {k: median(r[name][k] for r in rounds)
                      for k in rounds[0][name] if k.endswith("_ms")} for name in arms}
    return dict(opened=opened, questions=policy.stats, checked=checked, evidence=expected,
                library_sha256=sha256(library.read_bytes()).hexdigest(), rounds=rounds, medians=summary)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), suite.replay.trial.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
