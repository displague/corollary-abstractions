"""Freeze 0091 fits before importing or scoring any new word problems."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import torch

from operation_program import Program, Python
from quantity_literals import parse
import question_worlds
import requested_program as reader
import terminal_data

RESULTS = Path(__file__).resolve().parent/"results"
DIRECTORY = RESULTS/"requested-programs"
REPORT = RESULTS/"requested_programs.json"


def synthetic(worlds, excluded):
    rows = []
    cases = set()
    for facts, queries in worlds:
        if len(set(p for _, p, _ in queries)) < 2:
            raise ValueError("Vacuous world")
        for q, choice, expected in queries:
            raw = facts.strip()+" "+q.strip()
            sample = reader.prepare(raw)
            if sample is None or sample[0].words in excluded:
                raise ValueError("Bad input or exclusion overlap")
            text, start = sample
            if not start or not isinstance(expected, int):
                raise ValueError("Missing boundary or integer")
            actual = Program.decode(choice).execute(text.values, Python)
            if actual != expected or expected < 0:
                raise ValueError("Bad world label")
            rows.append((raw, choice))
            cases.add(text.words)
    return rows, cases


def dataset():
    corpus, held, audit = terminal_data.single_rows()
    excluded = terminal_data.svamp_words() | {parse(raw).words for raw, _ in held}
    generated, groups = synthetic(question_worlds.worlds(seed=91, count=1200), excluded)
    data = generated + corpus
    details = dict(gsm=audit, chains=terminal_data.chain_rows()[2],
                   generated=len(generated), unique_generated=len(groups),
                   operations=dict(Counter(choice[0] for _, choice in data)),
                   train_sha256=sha256(json.dumps(data).encode()).hexdigest())
    return data, corpus, held, json.loads(json.dumps(details))


def variants(corpus):
    for arm in reader.ARMS:
        if arm != "corpus" or len(corpus) >= 100:
            for seed in reader.SEEDS:
                yield f"{arm}-{seed}", arm, seed


def fit(directory, report):
    if report.exists() or directory.exists():
        raise FileExistsError("Preserve earlier checkpoints and evidence")
    data, corpus, _, info = dataset()
    directory.mkdir(parents=True)
    print(info["generated"], "generated,", len(corpus), "corpus", info["operations"], flush=True)
    weights = {}
    for key, arm, seed in variants(corpus):
        start = perf_counter()
        model = reader.train(corpus if arm == "corpus" else data, arm, seed)
        path = directory/f"{key}.pt"
        reader.save(model, path)
        weights[key] = dict(sha256=sha256(path.read_bytes()).hexdigest(), bytes=path.stat().st_size,
                            parameters=sum(p.numel() for p in model.parameters()),
                            seconds=round(perf_counter()-start, 3))
        print(key, weights[key]["seconds"], flush=True)
    with report.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(dict(inputs=info, weights=weights), stream, sort_keys=True, indent=2)
        stream.write("\n")


def load(directory=DIRECTORY, report=REPORT):
    data, corpus, held, inputs = dataset()
    ref = json.loads(report.read_bytes())
    if ref["inputs"] != inputs:
        raise ValueError("Changed training rows")
    models = {}
    for key, arm, seed in variants(corpus):
        path = directory/f"{key}.pt"
        if sha256(path.read_bytes()).hexdigest() != ref["weights"][key]["sha256"]:
            raise ValueError("Changed model")
        models[key] = reader.load(path, arm, seed)
    if models.keys() != ref["weights"].keys():
        raise ValueError("Changed variants")
    return models, data, held


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    torch.set_num_threads(1)
    fit(args.directory, args.report)
