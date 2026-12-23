"""Paired inference and conversation timings. No answers are used for routing."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import event_capture
import event_followup
import inquiry_parity
import turn_capture as trial
from turn_reader import fit, load, native, decision, PIN
from owner_choice.report import timing


def panels():
    vocab, models = load()
    groups = (event_capture.pairs(), event_followup.pairs(), trial.previous.schedule(),
              trial.trial.histories(), trial.histories())
    cases = list(inquiry_parity.selected(groups))
    library = trial.reader.chat.study.chat.typed.expression_engine.BINARY
    forms = fit.base.mention_ewt.verb_forms()
    results = {}
    for arm, readers in models.items():
        inputs = [fit.encode(a, b, vocab, forms, arm) for a, b in cases]
        comparison = native.measure(readers, library, inputs)
        typed = native.typed(readers)
        votes = [decision(typed(*case)) for case in inputs]
        observed = Counter(str(j) for yes, j in votes if yes and j is not None)
        if (len(observed) < 2 or not 0 < sum(v[0] for v in votes) < len(cases)
                or sum(v[0] for v in votes) != comparison["admitted"]):
            raise ValueError(f"Vacuous or inconsistent reference for {arm}")
        results[arm] = dict(**comparison, admitted_programs=dict(observed))
    return dict(panels=results, sources=fit.digest(cases), library_sha256=sha256(library.read_bytes()).hexdigest())


def sessions(study=trial, *, extra=None):
    """Every full transcript compared again under reversed run order."""
    histories = study.histories()
    chats, methods, _ = study.build()
    native_panel = methods["full"].infer
    before = extra(methods["full"]) if extra else {}
    calls, retries = native_panel.calls, native_panel.fallbacks
    rounds = []
    names = ("full", "typed")
    originals = []
    for phase in range(6):
        durations = {k: [] for k in names}
        for i, history in enumerate(histories):
            for k in (names if (phase+i)%2 else names[::-1]):
                record = trial.session(chats[k], history)
                durations[k].append(dict(ns=record.pop("ns")))
                if len(originals) == i:
                    originals.append(record)
                if record != originals[i]:
                    raise ValueError("Different replies, choices or traces")
        rounds.append({k: timing(values) for k, values in durations.items()})
    attempts = native_panel.calls-calls
    retries = native_panel.fallbacks-retries
    if not 0 <= retries < attempts:
        raise ValueError("Missing real native work")
    fingerprint = fit.digest(originals)
    if len(sys.argv) > 1:
        sealed = json.loads(Path(sys.argv[1]).read_bytes())["runs"]["split"]["full"]
        if fingerprint != fit.digest([{k: v for k, v in r.items() if k != "ns"} for r in sealed]):
            raise ValueError("Session drift from sealed comparison")
    result = dict(rounds=rounds, calls=attempts, retries=retries, sessions=fingerprint)
    if extra:
        result["additional"] = {k: v-before[k] for k, v in extra(methods["full"]).items()}
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(dict(fits=PIN, inputs=trial.INPUT, **panels(), **sessions()),
                         indent=2, sort_keys=True, allow_nan=False))
