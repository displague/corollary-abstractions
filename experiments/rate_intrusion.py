"""Count edit proposals on standalone GSM8K training questions, without scoring answers."""

import argparse
from dataclasses import replace
from fractions import Fraction
import hashlib
import json
from pathlib import Path

import torch

if __package__:
    from . import rate_grammar as grammar, word_problem_coverage as coverage
    from .rate_scenario import Rate, Scenario, Span
else:
    import rate_grammar as grammar
    import word_problem_coverage as coverage
    from rate_scenario import Rate, Scenario, Span

RESULTS = Path(__file__).parent / "results"
REPORT = RESULTS / "rate_intrusion.json"


def attempt(text, model):
    """Replay the same initial state and symbolic normalization as compare_rate_grammar."""
    walk = Scenario("walking", Rate(Fraction(13), "mile", "day", "usual"), Span(Fraction(60), "day"))
    walk.history.append(replace(walk.current, rate=replace(walk.current.rate, value=Fraction(20))))
    original = walk.current
    if model is None:
        before = list(walk.history)
        walk.reply(" ".join(text.casefold().replace("’", "'").strip(" .?!").split()))
        return before != walk.history, walk.current != original
    program = model.read(text)
    proposal = grammar.apply(program, walk.history)
    return bool(program), proposal is not None and proposal != original


def select(questions):
    import pyarrow.compute as pc

    rate, duration = (pc.match_substring_regex(questions, coverage.CUES[key], ignore_case=True)
                      for key in coverage.COMBINATIONS["rate_and_duration"])

    def totals():
        return dict(rows=0, empty=0, over_limit=0, eligible=0)

    counts = {"all": totals(), "rate_and_duration": totals()}
    eligible = []
    for text, cue in zip(questions.to_pylist(), pc.and_(rate, duration).to_pylist(), strict=True):
        length = sum(1 for _ in grammar.literals(text or ""))
        status = "empty" if not length else "over_limit" if length > grammar.LIMIT else "eligible"
        groups = ("all", "rate_and_duration") if cue else ("all",)
        for group in groups:
            counts[group]["rows"] += 1
            counts[group][status] += 1
        if status == "eligible":
            eligible.append((text, groups))
    return counts, eligible


def score(eligible, model):
    counts = {group: dict(proposals=0, changed_schedule=0) for group in ("all", "rate_and_duration")}
    for text, groups in eligible:
        proposed, changed = attempt(text, model)
        for group in groups:
            counts[group]["proposals"] += proposed
            counts[group]["changed_schedule"] += changed
    return counts


def evaluate(directory):
    import pyarrow.parquet as pq

    sources = json.loads((coverage.SOURCES / "manifest.json").read_bytes())["sources"]
    source = next(s for s in sources if s["id"] == coverage.GSM)
    pin, = source["files"]
    path = coverage.SOURCES / "archives" / source["archive_subdir"] / pin["filename"]
    coverage.verify(path, pin)
    questions = pq.ParquetFile(path).read(columns=["question"])["question"]
    if len(questions) != pin["row_count"]:
        raise ValueError("Training row count changed")
    counts, eligible = select(questions)
    frozen = json.loads((RESULTS / "rate_grammar.json").read_bytes())["readers"]
    readers = {"rules": score(eligible, None)}
    for seed in grammar.SEEDS:
        for architecture in ("bag", "gru"):
            label = f"{architecture}-{seed}"
            weights = directory / f"{label}.pt"
            digest = hashlib.sha256(weights.read_bytes()).hexdigest()
            if digest != frozen[label]["sha256"]:
                raise ValueError(f"Checkpoint mismatch for {label}")
            model = grammar.load(weights)
            readers[label] = dict(score(eligible, model), sha256=digest)
    return {
        "scope": "Standalone training questions. Proposals are a proxy, not verified errors.",
        "source": source["id"], "revision": source["hf_revision"], "sha256": pin["sha256"],
        "token_limit": grammar.LIMIT, "counts": counts, "readers": readers,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, default=grammar.DIRECTORY)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    rendered = json.dumps(evaluate(args.weights), indent=2, sort_keys=True) + "\n"
    if args.write:
        REPORT.write_bytes(rendered.encode())
    elif args.check:
        if rendered != REPORT.read_text(encoding="utf-8"):
            raise SystemExit("Edit proposal counts or digests changed")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
