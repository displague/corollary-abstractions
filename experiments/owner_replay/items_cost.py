"""Measure one candidate without loading the comparison arms. See ITEM_COST.md."""
import json
import subprocess
import sys
from time import perf_counter_ns
from unittest.mock import patch


def worker():
    import torch
    from experiments.owner_choice import learn, plain, report
    from . import balanced_models, counted_panels, initial_facts, items, items_reference, live, live_score
    from . import observer, observer_model, observer_sessions, observer_vote, verbs, verbs_sessions

    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        from dialogue import Chat

        prompts = items_reference.schedule()
        start = perf_counter_ns()
        speech_models = initial_facts.load("joint")
        item_models = balanced_models.load("project")
        loaded = perf_counter_ns()
        fitted = observer_model.qualify_files(speech_models)
        _, speech = observer_vote.qualify_panels(
            fitted, verbs.fit.ARM, acts=verbs.fit.ACTS, reading=verbs.Frame)["words"]
        _, nouns = observer_vote.qualify_panels(
            observer_model.qualify_files(item_models), ("words",), acts=counted_panels.fit.ACTS,
            reading=counted_panels.Roles)["words"]
        panels = perf_counter_ns()
        # No numeric turn delegates to observer. A change here must fail the replay.
        prior = observer.Candidate(None, observer_model.Sparse())
        dictionary = verbs.Dictionary()
        language = perf_counter_ns()
        chat = Chat(candidate=items.Candidate(prior, speech, dictionary, nouns))
        observer_sessions.prepare(chat)
        ready = perf_counter_ns()
        sessions, resets = [], []
        for prompt in prompts:
            sessions.append(live.capture(lambda p: observer_sessions.batch(chat, p)[0], prompt))
            before = perf_counter_ns()
            verbs_sessions.reset(chat)
            resets.append(dict(ns=perf_counter_ns()-before))
        counts = {k: dict(calls=r.calls, retries=r.fallbacks) for k, r in
                  (("judgment", speech), ("items", nouns))}
        if any(v["calls"] <= v["retries"] for v in counts.values()):
            raise ValueError("Missing native work")
        traces, encoding, retries = [], [], []

        def measure(f, samples):
            def call(*args, **kwargs):
                before = perf_counter_ns()
                result = f(*args, **kwargs)
                samples.append(perf_counter_ns()-before)
                return result
            return call

        # Record overhead in a separate pass so the primary timer excludes instrumentation.
        with patch.object(learn, "tokenize", measure(learn.tokenize, encoding)), \
                patch.object(speech, "reference", measure(speech.reference, retries)), \
                patch.object(nouns, "reference", measure(nouns.reference, retries)):
            for prompt, timed in zip(prompts, sessions, strict=True):
                replies, trace = verbs_sessions.trace(chat, prompt)
                if replies != timed["replies"]:
                    raise ValueError("Different timed and audited replies")
                traces.append(trace)
        if not encoding or len(retries) != sum(v["retries"] for v in counts.values()):
            raise ValueError("Inconsistent audit instrumentation")
        return dict(inputs=items_reference.INPUTS,
                    setup_ms=dict(load=(loaded-start)/1e6, qualification=(panels-loaded)/1e6,
                                  lexicon_and_sparse=(language-panels)/1e6,
                                  chat=(ready-language)/1e6, total=(ready-start)/1e6),
                    audit=dict(tokenizations=len(encoding), tokenization_ms=sum(encoding)/1e6,
                               retries=len(retries), retry_ms=sum(retries)/1e6),
                    timing=report.timing(sessions), resets=report.timing(resets), panels=counts,
                    transcripts=live_score.digest([s["replies"] for s in sessions]),
                    histories=live_score.digest(traces))


def run():
    from pathlib import Path
    source = Path(__file__).resolve().parents[1]/"results"/"items_fresh.json"
    report = json.loads(source.read_bytes())
    rows = []
    for _ in range(3):
        start = perf_counter_ns()
        raw = subprocess.check_output([sys.executable, "-B", "-c",
                                      "import json; from experiments.owner_replay.items_cost import worker; "
                                      "print(json.dumps(worker()))"])
        end = perf_counter_ns()
        result = json.loads(raw)
        if (result["inputs"] != report["inputs"]
                or result["transcripts"] != report["methods"]["items"]["transcripts"]
                or result["histories"] != report["audit"]["items"]["digest"]):
            raise ValueError("Standalone path failed to reproduce the blind run")
        rows.append(dict(**result, process_with_audit_ms=(end-start)/1e6))
    return rows


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
