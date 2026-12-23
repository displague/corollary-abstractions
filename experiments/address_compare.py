"""Native replacement check, all nine fits. Run from a trusted local release build.

Before opening public and signed native scores, expect every mask to match,
absolute error below 1e-4, zero guarded choice differences for both decoders,
under 5 percent retries and at least 2x lower median warm time per fit including
parsing, the full proposal and execution. Report direct kernel changes too.
Earlier 16-word synthetic timings measured a 267 us PyTorch forward pass
in a 443 us prediction. Fitting, model loading and qualification are separate.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter_ns

import torch
import address_native as native
import question_order as order
from operation_program import library_path


def population():
    signed, _ = order.challenge()
    rows, _ = order.families.public_rows()
    questions = json.loads((order.public_chat.DATA / "SVAMP.json").read_bytes())
    raw = [q["Body"].strip()+" "+q["Question"].strip() for q in questions]
    samples = [order.addresses.prepare(q) for q in raw]
    if samples != [r.sample for r in rows]:
        raise ValueError("Inputs changed")
    return raw + signed, samples + [order.addresses.prepare(q) for q in signed]


def timed(model, raw):
    start = perf_counter_ns()
    prediction = order.solve(model, raw)
    return prediction, (perf_counter_ns() - start)/1e6


def validate(model, raw, samples, offset):
    parity = native.compare(model, samples)
    # Direct comparison is singleton only. Also exercise the actual guarded
    # method against the original 64-row batching on all public questions.
    public = samples[:1000]
    scored = model.scores(public)
    prior = torch.cat([model.reference.scores(public[i:i+64]) for i in range(0, 1000, 64)])
    decoded = order.contrasts.decode(public, scored)
    if decoded != order.contrasts.decode(public, prior):
        raise ValueError("Guarded public choices differ from batch reference")
    batch = dict(zip(("raw", "count"), map(order.families.digest, decoded), strict=True))
    for m in (model, model.reference):
        order.solve(m, raw[0])
    initial = model.calls, model.fallbacks
    durations = [[], []]
    decisions = []
    for i, q in enumerate(raw):
        methods = [model.reference, model]
        out = {}
        for j in ((0, 1) if (i+offset) % 2 else (1, 0)):
            out[j], elapsed = timed(methods[j], q)
            durations[j].append(elapsed)
        if out[0] != out[1]:
            raise ValueError("Timed decisions disagree")
        decisions.append(out[0])
    calls, retries = model.calls - initial[0], model.fallbacks - initial[1]
    if calls != len(raw) or retries != parity["near_ties"]:
        raise ValueError("Unexpected fallback")
    return dict(qualification=model.qualification, parity=parity, batch=batch, calls=calls, retries=retries,
                decisions=order.families.digest(decisions),
                timings={k: dict(**order.public_chat.distribution(t), seconds=round(sum(t)/1000, 5))
                         for k, t in zip(("torch", "guarded"), durations, strict=True)})


@torch.inference_mode()
def run():
    raw, samples = population()
    binary = library_path()
    pin = sha256(binary.read_bytes()).hexdigest()
    start = perf_counter_ns()
    models = native.load_all()
    elapsed = (perf_counter_ns() - start)/1e6
    results = {k: validate(m, raw, samples, i) for i, (k, m) in enumerate(models.items())}
    if sha256(binary.read_bytes()).hexdigest() != pin:
        raise ValueError("Local binary changed")
    return dict(binary=pin, binary_bytes=binary.stat().st_size, weights=native.MANIFEST,
                system=dict(python=order.platform.python_version(), torch=str(torch.__version__),
                            numpy=native.np.__version__ if native.np is not None else None),
                load_and_qualify_ms=round(elapsed, 4), results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    opts = parser.parse_args()
    torch.set_num_threads(1)
    if opts.output.exists():
        raise FileExistsError(opts.output)
    measured = run()
    with opts.output.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(measured, stream, sort_keys=True, indent=2)
        stream.write("\n")
