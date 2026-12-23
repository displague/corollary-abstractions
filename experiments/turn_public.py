"""Two-turn adaptation of all pinned SVAMP items. See TURN-PROGRAMS.md.

Before measuring, expect fewer than half the questions to produce a
memory program, at least one early numerical reply and at least one
unsupported operation selected but not executed. Predict more correct
numbers with full than hidden questions, exact parity with typed Torch
and faster median sessions but fewer correct numbers than numeric Qwen.
Keep both complete history clocks and early strict numerical commitments.
No trained reader receives an item ID, target, category or task name.
"""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import count_source_reference as history, long_reference as qwen, public_chat as public
from experiments.owner_choice.report import timing


def schedule():
    """Use the published boundary on every row, even outside reader limits."""
    joined = public.cases("SVAMP")
    raw = (public.DATA/"SVAMP.json").read_bytes()
    if sha256(raw).hexdigest() != public.PINS["SVAMP"][2] or len(joined) != 1000:
        raise ValueError("Different SVAMP source")
    pairs = [[r["Body"].strip(), r["Question"].strip()] for r in json.loads(raw)]
    for pair, (text, gold) in zip(pairs, joined, strict=True):
        if not all(pair) or " ".join(pair) != text or type(gold) is not Fraction:
            raise ValueError("Changed turn boundary or nonnumeric answer")
    return pairs, [gold for _, gold in joined], public.controls(joined)


def positive(n):
    return type(n) is int and n > 0


def _validate(row, pair, reference):
    replies = row["replies"]
    if (row["input"] != history.digest(pair) or not positive(row["ns"])
            or type(replies) is not list or len(replies) != 2 or any(type(s) is not str for s in replies)):
        raise ValueError("Incomplete or mismatched history")
    if reference:
        clocks, cuts = row["turn_ns"], row["cuts"]
        if (type(clocks) is not list or len(clocks) != 2 or not all(map(positive, clocks))
                or sum(clocks) != row["ns"] or type(cuts) is not list or len(cuts) != 2
                or any(type(v) is not bool for v in cuts)):
            raise ValueError("Incorrect turn clocks or cuts")
    elif "cuts" in row or len(row["decisions"]) != 2 or len(row["traces"]) != 2:
        raise ValueError("Missing local observations")


def score(rows, pairs, labels, *, reference=False, fallback=None):
    """Only completed strict numeric outputs count. Retain every non-answer."""
    extract = qwen.decode if reference else public.extract
    codes, early = [], []
    other = [Counter(), Counter()]
    answers = sha256()
    for row, pair, gold in zip(rows, pairs, labels, strict=True):
        _validate(row, pair, reference)
        cuts = row["cuts"] if reference else [False, False]
        answers.update(json.dumps([row["input"], row["replies"], cuts]).encode()+b"\n")
        values = []
        for i, reply in enumerate(row["replies"]):
            value = None if cuts[i] else extract(reply)
            if type(value) is not Fraction:
                if cuts[i]:
                    category = "cut"
                elif reply == fallback:
                    category = "fallback"
                else:
                    category = "boolean" if value in ("true", "false") else value or "non_numeric"
                other[i][category] += 1
                value = None
            values.append(value)
        early.append(values[0] is not None)
        codes.append("u" if values[1] is None else "c" if values[1] == gold else "w")
    correct, wrong = codes.count("c"), codes.count("w")
    total_ns = sum(r["ns"] for r in rows)
    return dict(total=len(rows), correct=correct, wrong=wrong, unscored=codes.count("u"),
                coverage=(correct+wrong)/len(rows), outcomes="".join(codes), answers=answers.hexdigest(),
                first_numbers=sum(early), first_other=dict(other[0]), final_other=dict(other[1]),
                correct_without_early_number=sum(c == "c" and not n for c, n in zip(codes, early, strict=True)),
                timing=timing(rows), total_ms_per_correct=round(total_ns/1e6/correct, 4) if correct else None)


def reference(record, pairs, labels):
    system = record["system"]
    if (record["instruction"] != qwen.NUMERIC or record["files"]["model.safetensors"] != qwen.FILE
            or system["revision"] != qwen.REV or system["mode"] != "greedy" or system["dtype"] != "float16"
            or system["cap"] != qwen.CAP or not positive(record["setup_ns"])
            or not positive(record["gpu_peak_allocated"])):
        raise ValueError("Wrong reference settings or checkpoint")
    result = score(record["records"], pairs, labels, reference=True)
    return dict(**result, final=timing([dict(ns=r["turn_ns"][1]) for r in record["records"]]),
                setup_ns=record["setup_ns"], gpu_peak_allocated=record["gpu_peak_allocated"],
                system={k: system[k] for k in ("revision", "mode", "dtype", "cap", "device", "torch",
                                               "python", "transformers")}, model=qwen.FILE,
                prompt=sha256(qwen.NUMERIC.encode()).hexdigest())


def routes(rows, eligible):
    """A selected program may still fail nonnegative, exact execution."""
    stages = Counter()
    for row, available in zip(rows, eligible, strict=True):
        step, trace = row["decisions"][-1], row["traces"][-1] or {}
        if step and not available:
            raise ValueError("Spurious attempt")
        if not step:
            stages["preempted" if available else "no_candidate"] += 1
        elif step["stage"] == "program":
            stages["executed" if "distance" in trace else "unexecuted"] += 1
        else:
            stages[step["stage"]] += 1
    return dict(stages)


def local(pairs, labels):
    import torch
    import turn_capture as trial

    torch.set_num_threads(1)
    with trial.plain.offline(), torch.inference_mode():
        chats, options, setup = trial.build()
        arms = trial.READERS
        panels = {k: options[k].infer for k in trial.fit.ARMS}
        before = {k: (v.calls, v.fallbacks) for k, v in panels.items()}
        runs = {k: [] for k in arms}
        for i, pair in enumerate(pairs):
            j = i % len(arms)
            for name in arms[j:]+arms[:j]:
                runs[name].append(trial.session(chats[name], pair))
        trial.capture.equal_runs(runs["full"], runs["typed"])
        totals = {}
        for name, panel in panels.items():
            calls, retries = panel.calls-before[name][0], panel.fallbacks-before[name][1]
            expected = sum("present" in (r["decisions"][-1] or {})
                           for k, rows in runs.items() if getattr(options.get(k), "infer", None) is panel
                           for r in rows)
            if calls != expected or not 0 <= retries < calls:
                raise ValueError("Missing native work")
            totals[name] = dict(calls=calls, retries=retries)
        eligible = [bool(list(trial.reader.chat.study.observations([a], b))) for a, b in pairs]
        results = {}
        for name, rows in runs.items():
            results[name] = score(rows, pairs, labels, fallback=trial.grade.FALLBACK)
            if name not in ("plain", "frozen"):
                results[name]["routes"] = routes(rows, eligible)
    return dict(setup=setup, panel_totals=totals, candidates=sum(eligible), methods=results, fits=trial.reader.PIN)


def run(mode, path):
    pairs, labels, controls = schedule()
    report = dict(source=public.PINS["SVAMP"][2], schedule=history.digest(pairs), controls=controls)
    if mode in ("reference", "full"):
        report["reference"] = reference(json.loads(path.read_bytes()), pairs, labels)
    if mode in ("local", "full"):
        report["local"] = local(pairs, labels)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("local", "reference", "full"))
    parser.add_argument("reference", nargs="?", type=Path)
    args = parser.parse_args()
    if (args.mode == "local") != (args.reference is None):
        parser.error("Use a capture file for reference or full only")
    print(json.dumps(run(args.mode, args.reference), indent=2, sort_keys=True, allow_nan=False))
