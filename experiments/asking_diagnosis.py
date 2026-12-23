"""Opened information loss audit and supplied-decision experiment only."""
from collections import Counter, defaultdict
from fractions import Fraction
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_score as grade
from asking_capture import opened, reader, chat, trial, public, histories, old
from asking_reader import fit


def conflicts(codes, expected):
    groups = defaultdict(list)
    for i, (key, label) in enumerate(zip(codes, expected, strict=True)):
        groups[key].append((i+1, label))
    ambiguous = [g for g in groups.values() if len({y for _, y in g}) > 1]
    forced = sum(min(Counter(y for _, y in g).values()) for g in ambiguous)
    return dict(distinct=len(groups), forced=forced, conflicts=[[i for i, _ in g] for g in ambiguous])


def aliases(messages, asked, vocab):
    visible = [fit.words(m) for m in messages]
    levels = dict(raw=messages, masked=visible, masked_sorted=[tuple(sorted(v)) for v in visible])
    for arm in ("ordered", "bag"):
        x = [fit.encode(v, vocab, arm) for v in visible]
        levels[arm] = list(map(tuple, fit.reader.inputs(x, vocab, False).tolist()))
    unique = set(dict(zip(messages, range(len(messages)), strict=True)).values())
    return {k: dict(all=conflicts(rows, asked),
                    unique=conflicts([v for i, v in enumerate(rows) if i in unique],
                                     [v for i, v in enumerate(asked) if i in unique]),
                    identical_pairs=[j for j, (a, b) in enumerate(grade.contrasts(), 1) if rows[a] == rows[b]])
            for k, rows in levels.items()}


def outcomes(rows, lines, labels):
    numbers, events, exact = [], defaultdict(list), []
    for i, (row, pair) in enumerate(zip(rows, lines, strict=True)):
        for j, reply in enumerate(row["replies"]):
            k = i*2+j
            value = public.public.extract(reply)
            value = value if isinstance(value, Fraction) else None
            numbers.append(value)
            key, path = labels[k], row["paths"][j]
            if grade.proof(row, pair, j, key, value):
                exact.append(k+1)
            if key["value"] is None:
                continue
            trace, event = row["traces"][j], row["decisions"][j]
            if value is not None:
                reason = "right" if value == key["value"] else "wrong"
                if not trace:
                    reason += " without trace"
                elif j-trace.get("distance", int(trace["prior"])) != key["source"]:
                    reason += " source"
                elif trace.get("kind") == "program":
                    correct_op = trace["op"] == key["op"]
                    same_pair = sorted(trace["slots"]) == sorted(key["slots"])
                    if not same_pair:
                        reason += " pair" if correct_op else " both"
                    elif not correct_op:
                        reason += " operation"
                    elif value != key["value"]:
                        reason += " direction"
            elif path.get("ask") is False:
                reason = "request denied"
            elif event:
                reason = "memory "+event["stage"]
            else:
                reason = "no memory attempt"
            events[reason].append(k+1)
    return dict(marks=grade.marks(labels, numbers), exact=exact, stages=events,
                routes=opened.routes(rows, lines), digest=opened.ROLE._digest([dict(r, ns=None) for r in rows]))


def run():
    lines = histories()
    labels = grade.labels(lines, old.pinned("asking_keys.json", grade.KEY))
    messages = [m for pair in lines for m in pair]
    asks = [y["intent"] != "none" for y in labels]
    decisions = dict(zip(messages, asks, strict=True))
    if any(decisions[s] != flag for s, flag in zip(messages, asks, strict=True)):
        raise ValueError("Cannot control by the message alone")
    full = opened.reader.compose()[0]["full"]
    ordered = reader.compose(full)[0]["ordered"]
    loss = aliases(messages, asks, ordered.decide.vocab)
    options = dict(ordered=ordered, supplied=chat.Policy(full, lambda raw, _: decisions[raw]))
    result = {}
    for name, policy in options.items():
        rows = opened.sessions(chat.factory(policy), lines)
        result[name] = outcomes(rows, lines, labels)
    expected = json.loads((opened.ROOT/"asking_grade.json").read_bytes())["methods"]["ordered"]
    if any(result["ordered"][k] != expected[s] for k, s in (
            ("marks", "strict"), ("exact", "exact"), ("routes", "routes"))):
        raise ValueError("Changed frozen replies")
    return dict(loss=loss, **result)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
