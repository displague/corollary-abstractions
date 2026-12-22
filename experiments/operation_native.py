"""Export frozen tensors temporarily for an offline, CPU-only Rust comparison."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import torch

from operation_program import library_path
from operation_reader import BATCH, encode, SLOTS
from operation_trial import dataset, models, parse, PROBES, RECORD, WEIGHTS


def export(folder, model, encoded):
    if len(model.embedding.weight) != 2307:
        raise ValueError("Native experiment requires a 2307-row embedding")
    weights = folder / "parameters.bin"
    inputs = folder / "features.bin"
    with weights.open("wb") as out:
        for parameter in model.parameters():
            out.write(parameter.detach().numpy().astype("<f4", copy=False).tobytes())
    start = perf_counter_ns()
    with inputs.open("wb") as out:
        arrays = [x.numpy().astype(t, copy=False)
                  for x, t in zip(encoded, ("<u4", "<f4", "<i4", "<u4"), strict=True)]
        for row in zip(*arrays, strict=True):
            for field in row:
                out.write(field.tobytes())
    return weights, inputs, perf_counter_ns()-start


def native(executable, weights, inputs):
    start = perf_counter_ns()
    run = subprocess.run([executable, weights, inputs], check=True, capture_output=True, timeout=180)
    total = perf_counter_ns()-start
    times = [int(line.removeprefix("elapsed_ns=")) for line in run.stderr.decode().splitlines()]
    rows = [tuple(map(int, line.split())) for line in run.stdout.decode().splitlines()]
    if len(times) != 5 or min(times) <= 0 or any(len(row) != 3 for row in rows):
        raise ValueError("Unexpected reader output")
    return times, rows, total


@torch.inference_mode()
def reference(model, encoded, batch_size):
    # Decode the flat class to three integers in both paths. Pre-slice outside the timer.
    rows = list(zip(*(x.split(batch_size) for x in encoded), strict=True))
    durations = []
    for _ in range(6):
        result = []
        start = perf_counter_ns()
        for row in rows:
            for index in model(*row).flatten(1).argmax(1).tolist():
                pair, j = divmod(index, SLOTS)
                op, i = divmod(pair, SLOTS)
                result.append((op, i, j))
        durations.append(perf_counter_ns()-start)
    return durations[1:], result


def compare(model, texts, folder):
    binary = library_path().parent / ("reader.exe" if sys.platform == "win32" else "reader")
    encoded = encode(texts, model.vocab, model.blind)
    weights, inputs, prepare = export(folder, model, encoded)
    elapsed, predictions, wall = native(binary, weights, inputs)
    times, single = reference(model, encoded, 1)
    batches, batched = reference(model, encoded, BATCH)
    if batched != model.predict_many(texts):
        raise ValueError("Prepared and original Torch batches disagree")

    def disagreements(other):
        return sum(a != b for a, b in zip(predictions, other, strict=True))

    return dict(total=len(texts), rust_vs_single=disagreements(single), rust_vs_batch=disagreements(batched),
                rust_ns=elapsed, torch_ns=times, batch_ns=batches,
                rust_process_six_passes_ns=wall, feature_export_ns=prepare,
                batch_median_us=round(median(batches)/len(texts)/1000, 3),
                rust_median_us=round(median(elapsed)/len(texts)/1000, 3),
                torch_median_us=round(median(times)/len(texts)/1000, 3))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=WEIGHTS)
    parser.add_argument("--record", type=Path, default=RECORD)
    args = parser.parse_args()
    torch.set_num_threads(1)
    _, held, svamp, _ = dataset()
    texts = [t for t, _ in held + svamp] + [parse(q) for _, q, _, _ in PROBES]
    readers, _ = models(args.directory, json.loads(args.record.read_bytes())["weights"])
    with TemporaryDirectory() as tmp:
        scores = {name: compare(model, texts, Path(tmp)) for name, model in readers.items()}
    print(json.dumps(dict(torch=torch.__version__, platform=platform.system(), results=scores), indent=2))
    if any(r["rust_vs_single"] or r["rust_vs_batch"] for r in scores.values()):
        raise SystemExit("Different program selections")


if __name__ == "__main__":
    main()
