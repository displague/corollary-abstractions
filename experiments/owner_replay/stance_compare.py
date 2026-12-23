"""Check complete conversations, all prior scripts and per-seed logits.

Run explicitly with a trusted release build. For reproducible timings
use one fresh process for this script. Never run as part of user chat.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

from experiments.owner_choice import plain, report
from experiments.owner_choice.records import digest
from . import crossed, endorsement_trial as trial, scope_eval, scope_sparse, stance_native, support
from .support_repeat import Together


def parity(panel, texts):
    """Compare each eligible line directly to the original full forward pass."""
    count = skipped = retries = 0
    drift = 0.
    with torch.inference_mode():
        for text in texts:
            for model, frozen in zip(panel.fits, panel.buffers, strict=True):
                turn = model.request(text)
                if not turn or len(turn.quantities) != 1:
                    skipped += 1
                    continue
                fields = model.encode(turn, model.model.vocab)
                scores, _ = model.model(*(torch.tensor([x]) for x in fields))
                expected = scores[0].tolist()
                rust = panel.call(frozen, stance_native.inputs(fields))
                if rust.status:
                    raise ValueError("Invalid status on eligible input")
                delta = max(abs(a-b) for a, b in zip(expected, rust.intents, strict=True))
                if (not all(math.isfinite(v) for v in (*expected, *rust.intents))
                        or delta > stance_native.TOLERANCE):
                    raise ValueError("Stance drift")
                drift = max(drift, delta)
                chosen = stance_native.confident(rust.intents)
                if chosen is None:
                    retries += 1
                elif chosen != int(scores[0].argmax()):
                    raise ValueError("Stance decision mismatch")
                count += 1
    if count == 0:
        raise ValueError("No comparable scores")
    return dict(eligible=count, skipped=skipped, retries=retries, max_abs=drift)


def run(*, reserve=False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from dialogue import Chat
    from experiments.operation_program import library_path
    from whole_chat_cases import CASES
    torch.set_num_threads(1)
    reader = support.Reader(scope_sparse.Sparse())
    # Preserve the original comparison by default. In reserve, predict equal
    # histories and sources and a faster native median on all four cohorts.
    if reserve:
        from .reserve import Reserve
        candidate = Reserve
        cohorts = trial.COHORTS
    else:
        candidate = support.Candidate
        cohorts = trial.PINS
    histories = [(lines, story["question"]) for cohort in cohorts
                 for story in trial.stories(cohort) for lines in trial.histories(story)]
    previous = [line for case in CASES for line in case.turns]
    texts = sorted({line for lines, q in histories for line in (*lines, q)} | set(previous))
    modes = ("original", "batched", "native")
    panels, results = {}, {}
    for mode in modes:
        start = perf_counter_ns()
        panel = stance_native.Panel(mode)
        panels[mode] = panel
        results[mode] = dict(load_ms=round((perf_counter_ns()-start)/1e6, 4), rounds=[])
    original = None

    def measure(panel):
        def build():
            return Chat(candidate=candidate(reader, identify=Together(), endorsed=panel))
        rows = [scope_eval.chat_request(build, lines, q, trace_setup=True) for lines, q in histories]
        counters = panel.calls, panel.fallback
        scripts = crossed.scripts(build)
        panel.calls, panel.fallback = counters
        timing = report.timing(rows)
        for row in rows:
            del row["ns"]
        return timing, dict(history=digest(rows), scripts=digest(scripts))

    for shift in range(3):
        for mode in modes[shift:]+modes[:shift]:
            panel = panels[mode]
            timing, observed = measure(panel)
            results[mode]["rounds"].append(timing)
            if original is None:
                original = observed
            if observed != original:
                raise ValueError("Changed chat replies, sources or retained scripts")
    for mode, panel in panels.items():
        if mode != "original":
            results[mode].update(timed_projections=panel.calls, timed_fallbacks=panel.fallback)
    native = panels["native"]
    return dict(outputs=original, results=results, qualification=native.validation,
                binary=sha256(library_path().read_bytes()).hexdigest(),
                torch=torch.__version__, python=sys.version.split()[0], threads=torch.get_num_threads(),
                lines=len(texts), scripts=len(CASES), conversations=len(histories), checks=parity(native, texts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reserve", action="store_true")
    args = parser.parse_args()
    with plain.offline():
        print(json.dumps(run(reserve=args.reserve), indent=2, sort_keys=True))
