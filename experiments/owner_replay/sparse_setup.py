"""Measure complete sparse initialization on the opened verb study. See PADDING.md."""

from hashlib import sha256
import json
from statistics import median
import sys
from time import perf_counter_ns

import torch
from torch.nn.functional import normalize

from experiments.owner_choice import learn, plain
from . import observer_model as model, verbs_reference


def legacy(rows, vocab):
    """Original all-columns construction, keeping the same float64 normalization."""
    return normalize(torch.tensor([[d.get(t, 0) for t in vocab] for d in rows],
                                  dtype=torch.float64), dim=1)


def _digest(value):
    return sha256(json.dumps(value, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _sample(builder, messages):
    captured = []

    def capture(rows, vocab):
        x = builder(rows, vocab)
        captured.append(x)
        return x

    start = perf_counter_ns()
    reader = model.Sparse(_matrix=capture)
    elapsed = perf_counter_ns() - start

    # Inspect the normalized input without charging either arm for verification.
    matrix, = captured
    if matrix.dtype != torch.float64 or matrix.shape[1] != len(reader.w):
        raise ValueError("Changed training matrix layout")
    outputs = [reader.scores(tokens) for tokens in messages]
    evidence = dict(rows=matrix.shape[0], columns=matrix.shape[1],
                    nonzero=matrix.count_nonzero().item(), bytes=matrix.numel()*matrix.element_size(),
                    normalized_sha256=sha256(matrix.contiguous().numpy()).hexdigest(),
                    frequency_sha256=_digest(sorted(reader.frequency.items())),
                    weights_sha256=_digest(sorted(reader.w.items())), predictions_sha256=_digest(outputs))
    return elapsed, evidence


def compare(messages):
    if not messages:
        raise ValueError("No input messages")
    methods = {"legacy": legacy, "scatter": model._sparse_matrix}
    _, baseline = _sample(legacy, messages)
    if _sample(model._sparse_matrix, messages)[1] != baseline:
        raise ValueError("Sparse warm-up differs from legacy")

    trials = []
    for i in range(5):
        order = list(methods)[::1 if i % 2 == 0 else -1]
        times = {}
        for name in order:
            elapsed, actual = _sample(methods[name], messages)
            if actual != baseline:
                raise ValueError(f"Changed sparse evidence for {name}")
            times[name] = elapsed
        trials.append(dict(first=order[0], ns=times))
    medians = {k: median(row["ns"][k] for row in trials) for k in methods}
    reduction = 1 - medians["scatter"]/medians["legacy"]
    return dict(messages=len(messages), evidence=baseline, trials=trials,
                median_ms={k: v/1e6 for k, v in medians.items()},
                reduction=round(reduction, 6), prediction=medians["scatter"]*10 <= medians["legacy"]*7)


def run():
    sessions = verbs_reference.schedule()
    if len(sessions) != 128 or any(len(s) != 4 for s in sessions):
        raise ValueError("Incomplete opened verb schedule")
    messages = [learn.tokenize(text) for session in sessions for text in session]
    return dict(inputs=verbs_reference.INPUTS, sessions=len(sessions), **compare(messages),
                python=sys.version.split()[0], torch=str(torch.__version__), threads=torch.get_num_threads())


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
