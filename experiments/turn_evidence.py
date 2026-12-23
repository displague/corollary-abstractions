"""Stage audit on the opened SVAMP adaptation. Read equations only after inference."""
from collections import Counter
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import turn_capture as capture
import turn_public as public
import question_families as equations
from quantity_literals import parse
from turn_reader import chat, ROOT


def classify(row, code, gold, body):
    trace = row["traces"][-1] or {}
    event = row["decisions"][-1]
    if "distance" not in trace:
        if code != "u":
            return "other answer"
        if not event:
            return "no attempt"
        if event["stage"] == "program":
            return "invalid"
        if event.get("present") is False:
            return "missing"
        return event["stage"]
    if (trace["distance"] != 1 or trace.get("prior") is not True or trace["source"] != body
            or not event or event["stage"] != "program" or event.get("allowed") is not True
            or event.get("distance") != 1 or trace.get("total") != public.public.extract(row["replies"][-1])):
        raise ValueError("Untracked program")
    if gold is None:
        return "uncertified"
    if trace["op"] != equations.Program.decode(gold).op.name.lower():
        return "operation"
    if tuple(trace["slots"]) != gold[1:]:
        return "direction"
    if code != "c":
        raise ValueError("Invalid arithmetic")
    return "exact"


def compare(pairs, labels, rows, baseline, metadata):
    grade = public.score(rows, pairs, labels, fallback=capture.grade.FALLBACK)
    if (grade["answers"], grade["outcomes"]) != (baseline["answers"], baseline["outcomes"]):
        raise ValueError("Original replies changed")
    stages = Counter()
    counts = {}
    records = []
    for lines, record, code, gold in zip(pairs, rows, grade["outcomes"], metadata, strict=True):
        step = record["decisions"][-1]
        accessible = bool(step and step["allowed"] and gold is not None)
        status = classify(record, code, gold, lines[0])
        records.append((accessible, code, status))
        stages[status] += 1
        counts.setdefault(status, Counter())[code] += 1
    return dict(stages=dict(stages), by_grade=counts), records


def run():
    pairs, labels, _ = public.schedule()
    previous = json.loads((ROOT/"turn_public.json").read_bytes())
    methods = ("full", "turn", "hidden", "broken", "inferred", "overlap")
    chats, _, _ = capture.build()
    sessions = {name: [capture.session(chats[name], p) for p in pairs] for name in methods}
    # The following audit uses published equation labels only for assessment.
    annotated, kinds = equations.public_rows()
    inventory = Counter()
    answers = []
    for (body, query), y, row in zip(pairs, labels, annotated, strict=True):
        if y != row.answer:
            raise ValueError("Different public order")
        values = parse(body).values
        if not list(chat.study.observations([body], query)):
            inventory["body_"+str(len(values))] += 1
            answers.append(None)
        elif row.target is None:
            inventory["uncertified"] += 1
            answers.append(None)
        elif max(row.target[1:]) >= len(values):
            inventory["operand_in_question"] += 1
            answers.append(None)
        else:
            inventory["bound"] += 1
            answers.append(row.target)
    reports = {}
    records = {}
    for name in methods:
        reports[name], records[name] = compare(pairs, labels, sessions[name],
                                              previous["local"]["methods"][name], answers)
    paired = Counter()
    for (a, c, _), (b, d, _) in zip(records["full"], records["turn"], strict=True):
        if a != b:
            raise ValueError("Admission changed")
        if a:
            paired[c+d] += 1
    return dict(source=previous["source"], fits=capture.reader.PIN, equations=kinds,
                inventory=inventory, supported_transitions=paired, methods=reports)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), capture.plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
