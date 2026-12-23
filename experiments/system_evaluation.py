"""Run the same histories through each assembly. Keep answer keys in the parent."""

import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

import system_cases as cases
from system_worker import PROFILES

HERE = Path(__file__).resolve().parent
SCHEDULE = "e6b6403f40e60954bd2cb422040784e9fb2a8f82de3db8911851fe0c04827cf6"
REPORT = HERE/"results/assembled.json"


def capture(name, groups, reverse):
    histories = [lines for rows in groups.values() for lines in rows]
    if reverse:
        histories.reverse()
    start = perf_counter()
    raw = subprocess.run([sys.executable, "-B", str(HERE/"system_worker.py"), name],
                         input=json.dumps(histories), encoding="utf8", stdout=subprocess.PIPE,
                         check=True, env=dict(os.environ, PYTHONIOENCODING="utf-8",
                                              OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                                              HF_HUB_OFFLINE="1"))
    wall = perf_counter()-start
    record = json.loads(raw.stdout)
    if record.pop("name") != name:
        raise ValueError("Incorrect assembly")
    rows = record.pop("rows")
    if reverse:
        rows.reverse()
    replies, states, costs = unpack(groups, rows)
    return replies, states, dict(record, groups=costs, worker_seconds=round(wall, 4))


def unpack(groups, rows):
    replies, states, costs = {}, {}, {}
    start = 0
    for group, histories in groups.items():
        values = replies[group] = []
        traces = states[group] = []
        times, resets = [], []
        subset = rows[start:start+len(histories)]
        for lines, (elapsed, ns, answers, trace) in zip(histories, subset, strict=True):
            if (len(answers) != len(lines) or len(ns) != len(lines) or len(trace) != len(lines)
                    or any(type(t) is not int or t <= 0 for t in [elapsed, *ns])
                    or any(not isinstance(a, str) for a in answers)):
                raise ValueError(f"Invalid replay for {group}")
            values.append(answers)
            traces.append(trace)
            times.extend(t/1e6 for t in ns)
            resets.append(elapsed/1e6)
        start += len(subset)
        costs[group] = dict(histories=len(subset), turns=len(times), reset_ms=round(sum(resets), 4),
                            reply_ms=round(sum(times), 4), **cases.public.distribution(times))
    if start != len(rows):
        raise ValueError("Unmatched histories")
    return replies, states, costs


def surface(rows):
    """Visible cues can overlap. Neither punctuation nor an unscored reply proves abstention."""
    texts = [t for r in rows for t in r]
    return dict(question_marks=sum(t.rstrip().endswith("?") for t in texts),
                explicit_unknown=sum(t.startswith("I'm not sure how to answer that yet.") for t in texts))


def measure(reverse=False):
    start = perf_counter()
    groups, datasets, manifest = cases.schedule()
    if cases.suite.digest(manifest) != SCHEDULE:
        raise ValueError("Changed workload. Review and version it before comparing.")
    qwen, reference_codes = cases.reference()
    controls = {k: cases.public.controls(v) for k, v in datasets.items()}
    echo = cases.scripts(groups["scripts"])
    data = dict(schema=1, schedule=SCHEDULE, integration=cases.INTEGRATION, keys=cases.LABELS,
                controls=dict(public=controls, echo=echo),
                frozen_qwen=qwen, results={}, versus_default={})
    costs, evaluated = {}, {}
    for name in PROFILES:
        print(f"Evaluating {name}...", file=sys.stderr, flush=True)
        replies, states, cost = capture(name, groups, reverse)
        scores, codes = cases.score(replies, datasets, manifest)
        scores["integration"] = cases.integration(groups["integration"], replies["integration"],
                                                  states["integration"])
        scores["state_hashes"] = {k: cases.suite.digest(v) for k, v in states.items()}
        scores["reply_hashes"] = {k: cases.suite.digest(v) for k, v in replies.items()}
        scores["surface"] = {k: surface(v) for k, v in replies.items()}
        scores["versus_qwen"] = {k: cases.transitions(reference_codes[k], v) for k, v in codes.items()}
        data["results"][name] = scores
        costs[name] = cost
        for task in datasets:
            n = scores["public"][task]["correct"]
            timing = cost["groups"][task]
            timing["reply_ms_per_correct"] = round(timing["reply_ms"]/n, 4) if n else None
        evaluated[name] = dict(scores, codes=codes)
    data["versus_default"] = {k: cases.compare(evaluated["default"], v)
                              for k, v in evaluated.items() if k != "default"}
    data["versus_people"] = cases.compare(evaluated["people"], evaluated["composed"])
    data["supplied_roles"] = cases.supplied(groups["integration"])
    return dict(evidence=data, semantic_sha256=cases.suite.digest(data), costs=costs,
                reverse=reverse, python=platform.python_version(), elapsed_s=round(perf_counter()-start, 4))


def saved():
    report = json.loads(REPORT.read_bytes())
    data = report["evidence"]
    if (cases.suite.digest(data) != report["semantic_sha256"] or data["schedule"] != SCHEDULE
            or set(data["results"]) != set(PROFILES) or data["schema"] != 1
            or data["integration"] != cases.INTEGRATION or data["keys"] != cases.LABELS
            or data["supplied_roles"]["roles"] != cases.ROLES
            or data["supplied_roles"]["spans"] != cases.SPANS):
        raise ValueError("Saved report and evaluator do not match")
    return report


def tally(row):
    return f'{row["correct"]:4}/{row["wrong"]:4}/{row["unscored"]:4}'


def display(report):
    data = report["evidence"]
    print("Numeric results are right / wrong / unscored. Units are not graded on the rate-first set.")
    print("Assembly        Language 1250    Formal   Scripts   Edits   Cookie share   Rate-first 24    Extra/8")
    for name in PROFILES:
        result = data["results"][name]
        public = result["public"]
        new = result["integration"]
        edits = result["corrections"].count("c")
        portion = "pass" if result["probes"]["recipe"][-1] == "+" else "miss"
        print(f'{name:14} {tally(public["language"])}   {public["formal"]["correct"]:3}/500'
              f'   {result["scripts"]["complete"]:2}/16     {edits}/3     {portion:6}       '
              f'{tally(new["answerable"])}   {new["extra"]:2}/8')
    print("Qwen 1.5B     ", tally(data["frozen_qwen"]["public"]["language"]), "  frozen shared prompt")
    print("With supplied roles only,",
          data["supplied_roles"]["results"]["linked"]["correct"], "of 24. Excluded from chat scores.")
    print("Use --json for coverage, turn changes, costs and controls.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--saved", action="store_true", help="inspect the recorded run without models")
    mode.add_argument("--reverse", action="store_true", help="reverse histories, preserving turns within each")
    parser.add_argument("--json", action="store_true", help="write the full aggregate report to stdout")
    args = parser.parse_args()
    if args.saved:
        print("Saved research results. No live evaluation.", file=sys.stderr)
    report = saved() if args.saved else measure(args.reverse)
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
    else:
        display(report)
