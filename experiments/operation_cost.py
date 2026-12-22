"""Cost of one proposed step, separately from native and boundary costs."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

import torch

from operation_program import library_path, Program, Python, Rust
from operation_trial import models, parse, PROBES, RECORD, WEIGHTS
from public_chat import distribution

EXPECTED = 27_383_339
ROWS = 100_000
BIN = library_path().parent
SUFFIX = ".exe" if sys.platform == "win32" else ""


def scalar(engine):
    checksum = 0
    for i in range(ROWS):
        checksum += engine.calculate(i % 4, 12*(1+i % 32), 3)
        checksum += engine.transition(i % 3, 7, i % 32)
    return checksum


def native():
    out = subprocess.check_output([BIN/"examples"/("cost"+SUFFIX)], timeout=10)
    rounds = [dict(part.split(b"=") for part in line.split()) for line in out.splitlines()]
    if len(rounds) != 5 or any(int(row[b"checksum"]) != EXPECTED for row in rounds):
        raise ValueError("Bad native checksum")
    return [int(row[b"elapsed_ns"]) for row in rounds]


def wire_inputs():
    return "".join(f"{i%4} {12*(1+i%32)} 3 {i%3} 7 {i%32}\n" for i in range(ROWS)).encode()


def python_stream(payload):
    result = bytearray()
    for line in payload.splitlines():
        op, x, y, tag, old, value = map(int, line.split())
        a = Python.calculate(op, x, y)
        b = Python.transition(tag, old, value)
        result.extend(f"{a} {b}\n".encode())
    return bytes(result)


def rust_stream(payload):
    return subprocess.check_output([BIN/("stream"+SUFFIX)], input=payload, timeout=15)


def roundtrip():
    return sum(sum(map(int, line.split())) for line in rust_stream(wire_inputs()).splitlines())


def repeated(rust):
    payload = wire_inputs()
    expected = python_stream(payload)
    tasks = dict(python=lambda: scalar(Python), dll=lambda: scalar(rust),
                 python_text=lambda: python_stream(payload), rust_text=lambda: rust_stream(payload),
                 rust_roundtrip=roundtrip)
    times = {name: [] for name in tasks}
    for run in range(6):
        for name in (reversed(tasks) if run % 2 else tasks):
            start = perf_counter_ns()
            value = tasks[name]()
            elapsed = perf_counter_ns()-start
            if value != (expected if name.endswith("_text") else EXPECTED):
                raise ValueError(f"Unexpected output from {name}")
            if run:
                times[name].append(elapsed)
    times["native"] = native()
    return dict(checksum=EXPECTED, pairs=ROWS, ns=times,
                median_ms={k: round(median(v)/1e6, 4) for k, v in times.items()})


def single(model, rust):
    durations = {"python": [], "dll": []}
    for run in range(6):
        for index, (_, q, _, _) in enumerate(PROBES):
            results = []
            for name in (reversed(durations) if (run + index) % 2 else durations):
                engine = Python if name == "python" else rust
                start = perf_counter_ns()
                text = parse(q)
                choice = model.predict(text)
                result = Program.decode(choice).execute(text.values, engine)
                elapsed = perf_counter_ns()-start
                if run:
                    durations[name].append(elapsed/1e6)
                results.append((choice, result))
            if results[0] != results[1]:
                raise ValueError("Inconsistent proposals")
    return {k: dict(distribution(t), total=len(t)) for k, t in durations.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=WEIGHTS)
    parser.add_argument("--record", type=Path, default=RECORD)
    args = parser.parse_args()
    torch.set_num_threads(1)
    rust = Rust()
    readers, _ = models(args.directory, json.loads(args.record.read_bytes())["weights"])
    timings = repeated(rust)
    questions = {k: single(m, rust) for k, m in readers.items() if not m.blind}
    print(json.dumps(dict(python=platform.python_version(), torch=torch.__version__,
                          platform=platform.system(), loop=timings, questions=questions), indent=2))


if __name__ == "__main__":
    main()
