"""Opened SVAMP audit. Only the scorer sees equations. See TURN-OPERANDS.md."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from operation_program import Op, Program, Python
from quantity_literals import parse
import turn_width as wide
from turn_width import public, trial, ROOT


def relation(predicted, gold):
    """Compare pair, operation and finally orientation of directed operations."""
    x, y = Program.decode(predicted), Program.decode(gold)
    if {x.left, x.right} != {y.left, y.right}:
        return "operands" if x.op == y.op else "both"
    if x.op != y.op:
        return "operation"
    return "exact" if x.left == y.left else "direction"


def contrasts(bodies, golds, predictions):
    groups = defaultdict(list)
    for body, key, actual in zip(bodies, golds, predictions, strict=True):
        if key is not None:
            Program.decode(key)
            if actual is not None:
                Program.decode(actual)
            groups[body].append((key, actual))
    by_kind = {}
    for rows in groups.values():
        observed = set()
        for (ka, a), (kb, b) in combinations(rows, 2):
            kind = relation(ka, kb)
            if kind == "exact":
                continue
            stats = by_kind.setdefault(kind, dict(groups=0, pairs=0, attempted=0, exact=0))
            stats["groups"] += kind not in observed
            observed.add(kind)
            stats["pairs"] += 1
            stats["attempted"] += a is not None and b is not None
            stats["exact"] += a == ka and b == kb
    return by_kind


def selected(record, body, values):
    trace = record["traces"][-1] or {}
    if "distance" not in trace:
        return None
    step = record["decisions"][-1]
    choice = (int(Op[trace["op"].upper()]), *trace["slots"])
    result = Program.decode(choice).execute(values, Python)
    if (trace["distance"] != 1 or trace["source"] != body or trace.get("prior") is not True
            or not step or step["stage"] != "program" or step["allowed"] is not True or step["distance"] != 1
            or result is None or result < 0 or result != trace["total"]
            or result != public.public.extract(record["replies"][-1])):
        raise ValueError("Wrong source, addresses or arithmetic")
    return choice


def counts(rows):
    """Rows contain (arity, key status, source key, executed program, grade)."""
    marks, support, stages, matched, accidental = (Counter() for _ in range(5))
    for n, kind, key, actual, grade in rows:
        marks[grade] += 1
        support[kind] += 1
        if actual is None:
            stages["no_memory_program"] += 1
        elif key is None:
            stages[kind] += 1
        else:
            change = relation(actual, key)
            stages[change] += 1
            matched["executed"] += 1
            pair = sorted(key[1:])
            matched["first"] += pair == [0, 1]
            matched["last"] += pair == [n-2, n-1]
            matched["reader"] += change in ("exact", "operation", "direction")
            if change == "exact" and grade != "c":
                raise ValueError("Correct program with wrong answer")
            if change != "exact" and grade == "c":
                accidental[change] += 1

    def available(axis):
        return sum(stages[k] - accidental[k] for k in (axis, "direction"))

    return dict(items=len(rows), grades=marks, keys=support, stages=stages, matched_pairs=matched,
                lucky=accidental, repair_operation=available("operation"), repair_operands=available("operands"))


def audit(pairs, labels, rows, expected, targets):
    scores = public.score(rows, pairs, labels, fallback=trial.grade.FALLBACK)
    if any(scores[k] != v for k, v in expected["public"].items()
           if k not in ("timing", "total_ms_per_correct")):
        raise ValueError("Frozen two-turn answers changed")
    records, bodies = [], []
    absent = Counter()
    for (body, _), row, label, code, target in zip(pairs, rows, labels, scores["outcomes"], targets, strict=True):
        text = parse(body)
        n = len(text.values)
        if text.words != target.body or target.answer != label:
            raise ValueError("Unaligned answers or source")
        key = target.target
        kind = "source"
        if key is None:
            kind = "uncertified"
        elif max(key[1:]) >= n:
            kind = "question_operand"
            key = None
        elif Program.decode(key).execute(text.values, Python) != label:
            raise ValueError("Unaligned source operands")
        bodies.append(body)
        actual = selected(row, body, text.values)
        if actual is None:
            event = row["decisions"][-1]
            if event:
                reason = "unexecuted" if event["stage"] == "program" else event["stage"]
            else:
                reason = "other answer" if code != "u" else "no attempt"
            absent[reason] += 1
        records.append((n, kind, key, actual, code))
    by_size = {n: counts([r for r in records if r[0] == n]) for n in sorted({r[0] for r in records})}
    all_rows = counts(records)
    if all_rows["stages"]["exact"] != expected["evidence"]["exact"]:
        raise ValueError("Different exact programs")
    golds = [r[2] for r in records]
    predictions = [r[3] for r in records]
    return dict(answers=scores["answers"], first_numbers=scores["first_numbers"], total=all_rows,
                by_size=by_size, multiple=counts([r for r in records if r[0] >= 3]),
                absent=absent, contrasts=contrasts(bodies, golds, predictions),
                equal_answers=contrasts(zip(bodies, labels, strict=True), golds, predictions))


def run():
    earlier = json.loads((ROOT/"turn_width.json").read_bytes())
    pairs, labels, _ = public.schedule()
    methods, _ = wide.replay.reader.compose()
    runs = {}
    for mode in ("turn", "narrow", "add", "open", "inferred"):
        instance = wide.Trial(methods["overlap" if mode == "open" else "inferred"], mode)
        instance.reply(trial.loss.whole_chat.QUESTION)
        runs[mode] = [trial.session(instance, pair) for pair in pairs]
    targets, _ = wide.equations.public_rows()
    reports = {k: audit(pairs, labels, rows, earlier["results"][k], targets) for k, rows in runs.items()}
    if earlier["source"] != public.public.PINS["SVAMP"][2] or set(reports) != set(earlier["results"]):
        raise ValueError("Unrecognized earlier study")
    return dict(source=earlier["source"], methods=reports)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
