"""Guarded votes against frozen replies and source histories. See VOTE.md."""
from hashlib import sha256
import json
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, native, plain, report
from . import live, live_score, observer, observer_model as model, observer_reference, observer_vote
from . import observer_retention, observer_sessions as sessions


def replay(rows, panels, sparse, expected):
    from dialogue import Chat
    checks = {}
    lines = sorted({s for prompts in live.schedule(rows) for s in prompts})
    for arm, (prior, fast) in panels.items():
        name = "linked" if arm == "words" else "shape"
        check = observer_vote.compare(fast, lines)
        for line in lines:
            tokens = learn.tokenize(line)
            if prior(tokens) != fast.reference(tokens):
                raise ValueError("Previous vote differs from Python")
        for reader in (prior, fast):
            chat = Chat(candidate=observer.Candidate(reader, sparse))
            replies, events = sessions.inspect_chat(chat, rows)
            summary = dict(transcripts=live_score.digest(replies), trace=live_score.digest(events))
            if (summary["transcripts"] != expected["methods"][name]["transcripts"]
                    or summary["trace"] != expected["observation"][name]["digest"]):
                raise ValueError("Frozen transcripts or histories changed")
        checks[arm] = dict(**summary, **check)
    return checks


def clock(readers):
    prior, fast = readers
    return dict(earlier=(sum(m.calls for m in prior.models), sum(m.fallbacks for m in prior.models)),
                fused=(fast.calls, fast.fallbacks))


def timed(readers, samples, invoke, reset=None, expected=None):
    methods = dict(zip(("earlier", "fused"), readers, strict=True))
    results = []
    for phase in range(3):
        start = clock(readers)
        observations = {k: [] for k in methods}
        resets = {k: [] for k in methods}
        answers = {k: [] for k in methods}
        for j, item in enumerate(samples):
            for key in tuple(methods)[::(-1 if (j+phase) % 2 else 1)]:
                t = perf_counter_ns()
                answer = invoke(key, methods[key], item)
                elapsed = perf_counter_ns()-t
                if reset:
                    t = perf_counter_ns()
                    reset(key)
                    resets[key].append(dict(ns=perf_counter_ns()-t))
                observations[key].append(dict(ns=elapsed))
                answers[key].append(answer)
        if answers["earlier"] != answers["fused"]:
            raise ValueError("Decision drift in timed run")
        if expected and live_score.digest(answers["fused"]) != expected:
            raise ValueError("Timed replies differ from the frozen study")
        finish = clock(readers)
        trial = {}
        for k in methods:
            calls, retries = (b-a for a, b in zip(start[k], finish[k], strict=True))
            if calls <= retries:
                raise ValueError("No native work")
            trial[k] = dict(calls=calls, retries=retries, **report.timing(observations[k]))
            if reset:
                trial[k]["reset"] = report.timing(resets[k])
        if trial["earlier"]["calls"] != 3 * trial["fused"]["calls"]:
            raise ValueError("Different work")
        trial["median_reduction"] = round(1-trial["fused"]["median_ms"]/trial["earlier"]["median_ms"], 5)
        results.append(trial)
    return results


def compare(name, rows, panels, sparse):
    from dialogue import Chat
    report_file = model.fit.ROOT/("observer_"+name+".json")
    expected = json.loads(report_file.read_bytes())
    if expected["details"]["chats"]["ledger"] != model.PIN:
        raise ValueError("Changed baseline")
    checks = replay(rows, panels, sparse, expected)
    readers = panels["words"]
    earlier, fast = readers
    chats = {k: Chat(candidate=observer.Candidate(r, sparse))
             for k, r in (("earlier", earlier), ("fused", fast))}
    for chat in chats.values():
        sessions.prepare(chat)
    prompts = list(live.schedule(rows))
    cases = [learn.tokenize(s) for lines in prompts for s in lines[:3]]
    decisions = timed(readers, cases, lambda _, reader, tokens: reader(tokens))
    sessions_cost = timed(readers, prompts, lambda k, _, lines: sessions.batch(chats[k], lines)[0],
                          lambda k: sessions.reset(chats[k]), checks["words"]["transcripts"])
    improved = all(t["fused"][metric] < t["earlier"][metric]
                   for t in sessions_cost for metric in ("median_ms", "p95_ms"))
    return dict(checks=checks, faster=improved, prepared=decisions, sessions=sessions_cost,
                prediction=all(t["median_reduction"] >= .15 for t in sessions_cost))


def evidence(result):
    """Keep decisions, source checks and state, excluding elapsed times."""
    public = result["public"]
    replies = {k: v["candidate"]["outputs_sha256"] for k, v in public["tasks"].items()}
    cohorts = {name: {k: v for k, v in result[name].items() if k != "timing"}
               for name in ("assent", "detour")}
    return dict(outputs=replies, scripts=public["scripts"], probes=result["probes"],
                quantity=public["quantity_native"], **cohorts)


def retention():
    factory = observer_vote.Factory()
    if not isinstance(factory.panel, observer_vote.Fused):
        raise ValueError("Unqualified factory")
    frozen = json.loads((model.fit.ROOT/"observer_retention.json").read_bytes())
    result = observer_retention.run(factory)

    for k, v in evidence(frozen).items():
        if evidence(result)[k] != v:
            raise ValueError(f"Changed retention evidence for {k}")
    if factory.panel.calls <= factory.panel.fallbacks:
        raise ValueError("Unused panel")
    return dict(digest=live_score.digest(evidence(result)), calls=factory.panel.calls,
                retries=factory.panel.fallbacks)


def run():
    import expression_engine
    if expression_engine.backend() != "rust":
        raise ValueError("Expected the same expression backend")
    start = perf_counter_ns()
    panels = observer_vote.panels()
    loaded = round((perf_counter_ns()-start)/1e6, 4)
    sparse = model.Sparse()
    previous = live.read("live_blind.json", live.INPUTS)
    results = dict(previous=compare("previous", previous, panels, sparse),
                   fresh=compare("fresh", observer_reference.rows(), panels, sparse))
    results["retention"] = retention()
    model.approval()
    return dict(ledger=model.PIN, python=sys.version.split()[0], torch=str(torch.__version__),
                threads=torch.get_num_threads(), binary=sha256(native.BINARY.read_bytes()).hexdigest(),
                setup_ms=loaded, probes={arm: p.qualification for arm, (_, p) in panels.items()},
                **results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
