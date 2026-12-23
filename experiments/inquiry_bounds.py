"""Measure whole-chat opportunities separately from memory decisions on open data."""
from pathlib import Path
import json
import sys
from collections import Counter

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_chat as chat
import observation_capture as previous
from observation_bounds import writers
from observation_score import KEY, labels, evidence
from event_replay import ROLE, grade, loss, old, plain


def opened():
    for name, rows, keys in writers():
        yield name, rows, [dict(y, source=0 if y["value"] is not None else None) for y in keys]
    histories = previous.schedule()
    yield "three", histories, labels(histories, old.pinned("observation_keys.json", KEY))


def audit(traces, rows, keys, values, *, instrumented):
    stages = Counter()
    right, allowed, unsupported, bypass, possible = [], [], [], [], []
    for i, (group, history, key, value) in enumerate(zip(traces, rows, keys, values, strict=True), 1):
        step = group[-1]
        event = step["decision"]
        answer = step["trace"] or {}
        candidates = list(chat.study.observations(history[:-1], history[-1]))
        if candidates:
            possible.append(i)
        if value is not None and "distance" not in answer:
            bypass.append(i)
        if not event:
            stages[("preempted" if candidates else "no source") if instrumented else "unobserved"] += 1
            continue
        stages[event["stage"]] += 1
        source = len(history)-1-event["distance"]
        if "distance" in answer and (not event["allowed"] or event["distance"] != answer["distance"]):
            raise ValueError("Source or admission changed")
        if source == key["source"]:
            right.append(i)
            if event["allowed"]:
                allowed.append(i)
        elif event["allowed"] and key["value"] is None:
            unsupported.append(i)
    return dict(stages=dict(stages), possible=possible, ranked=right, allowed=allowed,
                admitted_unknown=unsupported, other_numbers=bypass)


def measure(policy, histories, keys):
    reader = chat.factory(policy)
    traces = [chat.diagnose(reader, lines) for lines in histories]
    rows = [dict(replies=[v["reply"] for v in group], traces=[v["trace"] for v in group])
            for group in traces]
    values = grade.numbers(rows, loss.public_chat.extract, -1)[0]
    return dict(**grade.marks(values, keys), **audit(traces, histories, keys, values,
                instrumented=isinstance(policy, chat.Policy)),
                proof=evidence(rows, histories, keys), digest=ROLE._digest(traces))


def run():
    models, _ = previous.methods()
    methods = dict(chat.controls(models), frozen=models["frozen"], sum=models["sum"])
    original = json.loads((chat.study.ROOT/"observation_ablation.json").read_bytes())
    names = {"one": "one", "two": "two", "three": "third"}
    result = {}
    for writer, histories, keys in opened():
        result[writer] = {name: measure(policy, histories, keys) for name, policy in methods.items()}
        for name in ("overlap", "project"):
            row = result[writer][name]
            prior = original[name][names[writer]]
            if any(row[k] != prior[k] for k in ("codes", "proof", "other_numbers")):
                raise ValueError("Original outcomes changed")
    return result


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), plain.offline():
        print(json.dumps(run(), sort_keys=True, indent=2))
