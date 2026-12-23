"""Paired fresh-process qualification and item replays. See QUALIFY.md."""
from collections import Counter
from contextlib import contextmanager, nullcontext
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns
from unittest.mock import patch


@contextmanager
def profile():
    """Instrument only the separate diagnostic workers, never timed sessions."""
    from experiments.owner_choice import learn, native
    from . import observer_model as model, observer_vote as vote

    ns, calls, result = Counter(), Counter(), {}
    stage = "fit"

    def time_call(module, name, label):
        original = getattr(module, name)

        def call(*args, **kwargs):
            nonlocal stage
            if label == "stage" and module is vote:
                stage = "panel"
            key = f"{stage}_{label}"
            start = perf_counter_ns()
            output = original(*args, **kwargs)
            ns[key] += perf_counter_ns() - start
            calls[key] += 1
            if label == "stage":
                stage = "fit"
            return output
        return patch.object(module, name, call)

    # Monitor only this code object. Leave the frozen module, its children
    # and their hooks alone even in the two untimed diagnostic processes.
    monitor = sys.monitoring
    slot, code = monitor.PROFILER_ID, learn.Reader.forward.__code__
    started = 0

    def begin(*args):
        nonlocal started
        started = perf_counter_ns()

    def finish(*args):
        elapsed = perf_counter_ns()-started
        key = f"{stage}_torch"
        ns[key] += elapsed
        calls[key] += 1

    with (time_call(model, "qualify_files", "stage"),
          time_call(vote, "_qualify_panels", "stage"),
          time_call(model, "approval", "approval"),
          time_call(native._Native, "logits", "logits"),
          time_call(vote._Checked, "capture", "save"),
          time_call(vote._Checked, "__call__", "reuse"),
          time_call(vote.Fused, "__call__", "vote")):
        monitor.use_tool_id(slot, "qualification profile")
        try:
            monitor.register_callback(slot, monitor.events.PY_START, begin)
            monitor.register_callback(slot, monitor.events.PY_RETURN, finish)
            monitor.set_local_events(slot, code, monitor.events.PY_START | monitor.events.PY_RETURN)
            yield result
        finally:
            monitor.set_local_events(slot, code, 0)
            monitor.register_callback(slot, monitor.events.PY_START, None)
            monitor.register_callback(slot, monitor.events.PY_RETURN, None)
            monitor.free_tool_id(slot)
    result.update(calls=dict(calls), ms={k: v/1e6 for k, v in ns.items()})


def worker(method, diagnostic):
    import torch
    from experiments.owner_choice import learn, native, plain, report
    from . import balanced_models, counted_panels, initial_facts, items, items_reference, live, live_score
    from . import observer, observer_model, observer_sessions, observer_vote, verbs, verbs_sessions

    def qualify(models, arms, **options):
        if method == "before":
            return observer_vote.qualify_panels(observer_model.qualify_files(models), arms, **options)
        return observer_vote.qualify_fits(models, arms, **options)

    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        from dialogue import Chat

        prompts = items_reference.schedule()
        with (profile() if diagnostic else nullcontext()) as stages:
            start = perf_counter_ns()
            speech_models = initial_facts.load("joint")
            item_models = balanced_models.load("project")
            loaded = perf_counter_ns()
            first, speech = qualify(speech_models, verbs.fit.ARM, acts=verbs.fit.ACTS, reading=verbs.Frame)["words"]
            second, nouns = qualify(item_models, ("words",), acts=counted_panels.fit.ACTS,
                                    reading=counted_panels.Roles)["words"]
            panels = perf_counter_ns()
        if diagnostic:
            stages["total_ms"] = (panels-loaded)/1e6
            return stages

        prior = observer.Candidate(None, observer_model.Sparse())
        dictionary = verbs.Dictionary()
        language = perf_counter_ns()
        chat = Chat(candidate=items.Candidate(prior, speech, dictionary, nouns))
        observer_sessions.prepare(chat)
        ready = perf_counter_ns()
        first_session = None
        sessions, resets, traces = [], [], []
        for prompt in prompts:
            sessions.append(live.capture(lambda p: observer_sessions.batch(chat, p)[0], prompt))
            before = perf_counter_ns()
            verbs_sessions.reset(chat)
            resets.append(dict(ns=perf_counter_ns()-before))
            if first_session is None:
                first_session = before
        readers = dict(judgment=(first, speech), items=(second, nouns))
        counts = {k: dict(calls=p.calls, retries=p.fallbacks) for k, (_, p) in readers.items()}
        for prompt, timed in zip(prompts, sessions, strict=True):
            replies, trace = verbs_sessions.trace(chat, prompt)
            if replies != timed["replies"]:
                raise ValueError("Different timed and traced replies")
            traces.append(trace)
        checks = {k: dict(fits={s: m.qualification for s, m in zip(learn.SEEDS, a.models, strict=True)},
                          panel=p.qualification) for k, (a, p) in readers.items()}
        return dict(ready_ns=ready, first_session_ns=first_session,
                    setup_ms=dict(load=(loaded-start)/1e6, qualification=(panels-loaded)/1e6,
                                  lexicon_and_sparse=(language-panels)/1e6, chat=(ready-language)/1e6,
                                  total=(ready-start)/1e6),
                    timing=report.timing(sessions), resets=report.timing(resets),
                    inputs=items_reference.INPUTS, panels=counts, qualification=checks,
                    transcripts=live_score.digest([s["replies"] for s in sessions]),
                    histories=live_score.digest(traces), binary=sha256(native.BINARY.read_bytes()).hexdigest(),
                    threads=torch.get_num_threads(), torch=str(torch.__version__), python=sys.version.split()[0])


def fresh(method, diagnostic=False):
    command = [sys.executable, "-B", "-m", "experiments.owner_replay.qualify_cost", method]
    if diagnostic:
        command.append("profile")
    env = dict(os.environ, OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
    start = perf_counter_ns()
    raw = subprocess.check_output(command, env=env)
    end = perf_counter_ns()
    result = json.loads(raw)
    if not diagnostic:
        # The performance counter is shared by processes on this host.
        ready, first = result.pop("ready_ns"), result.pop("first_session_ns")
        if not start < ready < first < end:
            raise ValueError("Inconsistent process clocks")
        result["process_ms"] = dict(ready=(ready-start)/1e6, first_session=(first-start)/1e6,
                                    with_trace=(end-start)/1e6)
    return result


def run():
    root = Path(__file__).resolve().parents[1]/"results"
    frozen = json.loads((root/"items_fresh.json").read_bytes())
    baseline = json.loads((root/"items_cost.json").read_bytes())[0]
    methods = ("before", "after")
    checks, pairs = None, []
    for index in range(3):
        order = methods[::1 if index % 2 == 0 else -1]
        pair = dict(order=order)
        for method in order:
            row = fresh(method)
            if (row["inputs"] != frozen["inputs"] or row["threads"] != 1
                    or row["transcripts"] != frozen["methods"]["items"]["transcripts"]
                    or row["histories"] != frozen["audit"]["items"]["digest"]
                    or row["timing"]["requests"] != 128 or row["resets"]["requests"] != 128
                    or row["panels"] != baseline["panels"]):
                raise ValueError("Changed standalone replay")
            pair[method] = {k: row.pop(k) for k in ("setup_ms", "timing", "resets", "process_ms")}
            if checks is not None and checks != row:
                raise ValueError("Qualification, replay or environment changed")
            checks = row
        pairs.append(pair)
    profiles = {m: fresh(m, diagnostic=True) for m in methods}
    for method, data in profiles.items():
        calls = data["calls"]
        reused = 204 if method == "after" else 0
        if (calls["fit_torch"] != 204 or calls["fit_logits"] != 408 or calls["panel_vote"] != 72
                or calls["fit_approval"] != 6 or calls["panel_approval"] != 4
                or calls.get("fit_save", 0) != reused or calls.get("panel_reuse", 0) != reused
                or calls.get("panel_torch", 0) != 204-reused):
            raise ValueError("Unexpected number of probe calls")
    before = profiles["before"]
    repeated = before["ms"]["panel_torch"]/before["total_ms"]
    reduction = {}
    for stage in ("qualification", "total"):
        old, new = (median(pair[m]["setup_ms"][stage] for pair in pairs) for m in methods)
        reduction[stage] = 1-new/old
    return dict(clock="perf_counter_ns", checks=checks, pairs=pairs, profiles=profiles,
                repeated_torch_fraction=repeated, median_reduction=reduction,
                predictions=dict(repeated=repeated >= .30, qualification=reduction["qualification"] >= .25,
                                 setup=reduction["total"] >= .10))


if __name__ == "__main__":
    result = run() if len(sys.argv) == 1 else worker(sys.argv[1], "profile" in sys.argv)
    print(json.dumps(result, sort_keys=True, indent=2))
