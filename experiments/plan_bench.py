"""Check every logged reply, then time whole histories with and without native plan scoring."""
from dataclasses import replace
import json
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import plan_capture as capture
import plan_native as native
import portion_retention as retention
from portion_capture import history, suite
from portion_score import stable


def run(directory, *, combined=False, people=False):
    if people:
        import people_capture as study
        import people_native as portion_native
        name, combined = "people", True
    elif combined:
        import clause_capture as study
        import portion_native
        name = "clause"
    else:
        study, name = capture, "plan"
    dialog = json.loads((directory/(name+"_dialog.json")).read_bytes())
    previous = json.loads((directory/(name+"_retention.json")).read_bytes())
    if dialog["fit"] != study.FIT:
        raise ValueError("Changed reader receipt")
    groups = study.schedules()
    methods = study.policies()
    original = methods["ordered"]
    start = perf_counter_ns()
    guard = native.Guarded(original.opening, native.quantity_native.BINARY)
    candidate = replace(original, opening=guard)
    if combined:
        panel = portion_native.Guarded(original.panel, native.quantity_native.BINARY)
        candidate = replace(candidate, panel=panel)
    setup = perf_counter_ns()-start
    factory = study.chat.factory
    receipt = retention.run(lambda: dict(methods, ordered=candidate), study.PREVIOUS, factory)
    if receipt["evidence_sha256"] != previous["evidence_sha256"]:
        raise ValueError("Public or earlier writer drift")
    sessions = {}
    for label, policy in (("torch", original), ("rust", candidate)):
        session = sessions[label] = factory(policy)
        session._load()
        session.problems._models()
        session.reply(suite.QUESTION)
    for name, group in groups.items():
        for lines, expected in zip(group, dialog["runs"][name]["ordered"], strict=True):
            observed = history(sessions["rust"], lines)
            if json.loads(json.dumps(stable(observed))) != stable(expected):
                raise ValueError("Native changed a reply, address or state")
    audit = guard.report()
    if audit["failures"] or not audit["logits"]:
        raise ValueError("Missing audit")
    guard.audit = False
    guard.reset()
    extra = {}
    if combined:
        if panel.failures or not panel.calls:
            raise ValueError("Missing allocation audit")
        extra["allocation"] = dict(calls=panel.calls, retries=panel.retries, errors=panel.errors,
                                   packed_bytes=panel.bytes, qualification=panel.qualification)
        panel.audit = False
        panel.calls = panel.retries = 0
    samples = {k: [] for k in sessions}
    times = {k: [] for k in sessions}
    for i in range(6):
        for name in list(sessions)[::1 if i % 2 == 0 else -1]:
            begin = perf_counter_ns()
            rows = [history(sessions[name], lines) for lines in groups["blind"]]
            elapsed = perf_counter_ns()-begin
            if json.loads(json.dumps(stable(rows))) != stable(dialog["runs"]["blind"]["ordered"]):
                raise ValueError("Timing replay drift")
            samples[name].append(elapsed/1e6)
            times[name].extend(r["ns"]/1e6 for r in rows)
    if guard.failures or not guard.calls:
        raise ValueError("Native scorer unavailable")
    if combined:
        if panel.failures or not panel.calls:
            raise ValueError("Native allocation scorer unavailable")
        extra["allocation"].update(timed_calls=panel.calls, timed_retries=panel.retries)
    return dict(openings=capture.fit.digest(stable(dialog)), retention=receipt["evidence_sha256"],
                packed_bytes=guard.bytes, setup_ms=setup/1e6, qualification=guard.qualification,
                audit=audit, timed=guard.report(), total_ms=samples,
                median_ms={k: median(v) for k, v in samples.items()},
                history_ms={k: dict(p50=median(v), p95=sorted(v)[(len(v)*95-1)//100]) for k, v in times.items()},
                **extra)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (capture.fit.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        if sys.argv[2:] not in ([], ["--combined"], ["--people"]):
            raise SystemExit("Unknown trial")
        print(json.dumps(run(Path(sys.argv[1]), combined="--combined" in sys.argv, people="--people" in sys.argv),
                         sort_keys=True, indent=2, allow_nan=False))
