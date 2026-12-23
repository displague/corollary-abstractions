"""CPU comparison on invented controls and regenerated training draws only.

Predict <=1e-4 absolute drift for every score, no changed guarded proposals,
and a lower warm single-reader median including tokenization, conversion and
decoding. This measures implementation parity, not language accuracy.
"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter_ns

import torch

if __package__:
    from . import learn, native
else:
    import learn
    import native


def samples():
    rows = learn.examples()
    digest = sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()
    if digest != native.manifest()["training_sha256"]:
        raise ValueError("Changed training draws")
    rng = Random(13673)
    training = []
    for i in range(len(learn.INTENTS)):
        unique = sorted({tuple(tokens) for tokens, y in rows if y[0] == i})
        for tokens in rng.sample(unique, 24):
            line = " ".join(tokens)
            if learn.tokenize(line) != list(tokens):
                raise ValueError("Training tokens changed in reconstruction")
            training.append(line)
    rng.shuffle(training)
    invented = ["", "  _\n_ ", "zop " * 32, "zop " * 65,
                "Vûna’s Flubs fit ٠٣ røls!", "3.8", "0", "I\tZÔ?\n", "qux " * 31]
    for n in range(1, learn.WIDTH):
        invented.append(" ".join(rng.choices(("zop", "Rïv", "holds", "?", "18", "s", ","), k=n)))
    return dict(training=training, invented=invented)


@torch.inference_mode()
def compare(model, cases):
    checks = {}
    for name, lines in cases.items():
        row = checks[name] = dict(inputs=len(lines), non_declines=0, max_intent_error=0.,
                                  max_pointer_error=0., raw_intent_mismatches=0,
                                  raw_pointer_mismatches=0, decision_mismatches=0, retries=0)
        calls = model.calls
        valid = 0
        for line in lines:
            expected = learn.predict(model.reference, line)
            row["non_declines"] += expected != learn.DECLINE
            before = model.fallbacks
            actual = native.predict(model, line)
            retried = model.fallbacks - before
            row["retries"] += retried
            row["decision_mismatches"] += actual != expected
            tokens = learn.tokenize(line)
            if not 0 < len(tokens) < learn.WIDTH:
                if actual != learn.DECLINE:
                    raise ValueError("Expected a decoder decline")
                continue
            valid += 1
            x = learn.encode(tokens, model.vocab, model.arm)
            inputs = tuple(torch.tensor([v]) for v in x)
            reference = model.reference(*inputs)
            raw = model.logits(*inputs)
            for key, a, b in zip(("intent", "pointer"), reference, raw, strict=True):
                error = (a - b).abs().max().item()
                if not math.isfinite(error) or error > native.TOLERANCE:
                    raise ValueError(f"Excessive {key} drift on {name} input {valid}")
                field = f"max_{key}_error"
                row[field] = max(row[field], error)
                misses = (a.argmax(1) != b.argmax(1)).sum().item()
                row[f"raw_{key}_mismatches"] += misses
                if misses and not retried:
                    raise ValueError(f"Changed {key} without reference retry")
        row["calls"] = model.calls - calls
        if (row["decision_mismatches"] or row["calls"] != valid or row["retries"] >= valid
                or (name == "training" and not 0 < row["non_declines"] < len(lines))):
            raise ValueError(f"Changed or unexercised choice predictions on {name}")
    return checks


def summary(times):
    return {k: dict(n=len(v), median=median(v), p95=sorted(v)[math.ceil(.95*len(v))-1])
            for k, v in times.items()}


def benchmark():
    start = native.receipt()
    provenance = json.loads(start)
    del provenance["checkout"]
    cases = samples()
    overall = {"python": [], "rust": []}
    results = {}
    rounds = 4
    for arm, seed in native.PINS:
        t0 = perf_counter_ns()
        rust = native.load(arm, seed)
        t1 = perf_counter_ns()
        python = learn.load(arm, seed)
        t2 = perf_counter_ns()
        checks = compare(rust, cases)
        models = {"python": python, "rust": rust}
        times = {k: [] for k in models}
        lines = cases["training"]
        # Warm both models and interleave paired calls, alternating first position.
        targets = [learn.predict(python, line) for line in lines]
        if [native.predict(rust, line) for line in lines] != targets:
            raise ValueError("Changed warm-up prediction")
        calls, retries = rust.calls, rust.fallbacks
        for r in range(rounds):
            for i, line in enumerate(lines):
                for key in (models if (r+i) % 2 else reversed(models)):
                    prediction = native.predict if key == "rust" else learn.predict
                    model = models[key]
                    begin = perf_counter_ns()
                    result = prediction(model, line)
                    elapsed = perf_counter_ns() - begin
                    if result != targets[i]:
                        raise ValueError(f"Changed {key} prediction during timing")
                    times[key].append(elapsed / 1e6)
        if rust.calls - calls != len(lines) * rounds:
            raise ValueError("Missing native calls")
        for key in overall:
            overall[key].extend(times[key])
        results[f"{arm}-{seed}"] = dict(checks=checks, training_ms=summary(times),
                                       setup_ms=dict(rust=(t1-t0)/1e6, python=(t2-t1)/1e6),
                                       timed_retries=rust.fallbacks-retries)
    if native.receipt() != start:
        raise ValueError("Files changed during benchmark")
    return dict(provenance=provenance, threads=torch.get_num_threads(), rounds=rounds,
                samples_sha256=sha256(json.dumps(cases, sort_keys=True).encode()).hexdigest(),
                training_ms=summary(overall), readers=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Save to a new file")
    args = parser.parse_args()
    torch.set_num_threads(1)
    report = json.dumps(benchmark(), sort_keys=True, indent=2)
    if args.out:
        with args.out.open("x", encoding="utf8", newline="\n") as f:
            print(report, file=f)
    print(report)
