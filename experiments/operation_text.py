"""Export a frozen vocabulary + three fits and check a warm Rust proposal service."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import torch

from operation_program import library_path, Program, Python
from operation_trial import cases, data, dataset, models, parse, PROBES, RECORD, SEEDS, WEIGHTS
from public_chat import distribution

BINARY = library_path().parent / ("reader.exe" if sys.platform == "win32" else "reader")
INVALID_INPUTS = ("", "one hundred", "3 crates", "7.5 plus 4", "three 1/2 and 7",
                  "20% of 5", "-3 and 6", "5 plus 1,000", "3 and 999999999", "1 "*11,
                  "2 3 "+"word "*128, "0 "*801, "2 café 3")
VALID_INPUTS = ("0 and 2", "17 books for every 14 shelves", "a dozen costs $24",
                "3 2 1 4 5 6 7 8 9 10")


def export(directory, readers):
    directory.mkdir(exist_ok=False, parents=True)
    vocab = readers[0].vocab
    if len(vocab) != 2305 or any(m.blind or m.vocab != vocab for m in readers):
        raise ValueError("Expected one shared word vocabulary")
    words = sorted(vocab, key=vocab.get)
    (directory/"vocab.txt").write_bytes(("\n".join(words)+"\n").encode())
    for seed, model in zip(SEEDS, readers, strict=True):
        if seed != model.seed:
            raise ValueError("Wrong checkpoint order")
        with (directory/f"words-{seed}.bin").open("xb") as out:
            for parameter in model.parameters():
                out.write(parameter.detach().numpy().astype("<f4", copy=False).tobytes())


def inputs():
    _, held, _, _ = dataset()
    needed = {t for t, _ in held}
    raw = {}
    for q, a in data.source():
        row = data.annotation(q, a)
        if row and row[0] in needed:
            raw.setdefault(row[0], q)
    questions = [raw[t] for t, _ in held]
    questions.extend(q for q, _ in cases("SVAMP"))
    questions.extend(q for _, q, _, _ in PROBES)
    if any("\r" in q or "\n" in q for q in questions):
        raise ValueError("One question per line required")
    return questions


def reference(question, readers):
    text = parse(question)
    if not text or len(text.values) < 2:
        return "unsupported"
    votes = []
    for model in readers:
        op, i, j = model.predict(text)
        value = Program.decode((op, i, j)).execute(text.values, Python)
        votes.append(f"{op} {i} {j} {value if value is not None else 'invalid'}")
    return " | ".join(votes)


def ask(process, question):
    process.stdin.write(question.encode()+b"\n")
    process.stdin.flush()
    line = process.stdout.readline()
    if not line:
        raise RuntimeError("Reader stopped unexpectedly")
    return line.decode("ascii").strip()


def verify(directory, readers, questions):
    with TemporaryDirectory() as tmp:
        broken = Path(tmp)/"broken"
        export(broken, readers)
        (broken/"vocab.txt").write_bytes(b"<num>\n")
        if subprocess.run([BINARY, "--text", broken], input=b"", capture_output=True,
                          timeout=15).returncode == 0:
            raise ValueError("Truncated vocabulary accepted")
    times = {"rust": [], "python": []}
    counts = Counter()
    first = VALID_INPUTS[1]
    start = perf_counter_ns()
    with subprocess.Popen([BINARY, "--text", directory], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as process:
        reply = ask(process, first)
        initial_ms = (perf_counter_ns()-start)/1e6
        if reply != reference(first, readers):
            raise ValueError("First reply mismatch")
        for q in INVALID_INPUTS:
            if ask(process, q) != "unsupported":
                raise ValueError("Accepted malformed input")
        for q in VALID_INPUTS:
            if ask(process, q) != reference(q, readers):
                raise ValueError("Valid input mismatch")
        for index, q in enumerate(questions):
            if not q.isascii():
                if ask(process, q) != "unsupported":
                    raise ValueError("Accepted non-ASCII input")
                counts["outside_ascii"] += 1
                continue
            answers = {}
            for key in (times if index % 2 else reversed(times)):
                start = perf_counter_ns()
                reply = ask(process, q) if key == "rust" else reference(q, readers)
                times[key].append((perf_counter_ns()-start)/1e6)
                answers[key] = reply
            if answers["rust"] == "unsupported" or answers["rust"] != answers["python"]:
                raise ValueError(f"Unexpected native response at index {index}")
            counts["matched"] += 1
        process.stdin.close()
        if process.wait(timeout=15):
            raise RuntimeError("Reader exit failure")
    return dict(total=len(questions), **counts, first_rust_ms=initial_ms, invalid=len(INVALID_INPUTS),
                valid=len(VALID_INPUTS), **{name: distribution(t) for name, t in times.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=WEIGHTS)
    parser.add_argument("--record", type=Path, default=RECORD)
    parser.add_argument("--export", type=Path, help="Export only. Destination must be new.")
    args = parser.parse_args()
    torch.set_num_threads(1)
    loaded, _ = models(args.directory, json.loads(args.record.read_bytes())["weights"])
    readers = [loaded[f"words-{seed}"] for seed in SEEDS]
    if args.export:
        export(args.export, readers)
        return
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)/"readers"
        start = perf_counter_ns()
        export(directory, readers)
        export_ms = (perf_counter_ns()-start)/1e6
        report = verify(directory, readers, inputs())
        print(json.dumps(dict(export_ms=export_ms, **report), indent=2))


if __name__ == "__main__":
    main()
