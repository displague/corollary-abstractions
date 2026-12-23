"""Cross both original requests with both histories. Evaluation only."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from turn_operands import Program, Python, ROOT, parse, public, relation, selected, trial, wide


def schedule(pairs):
    """Use only the raw histories. Keep the entire diagonal at the front."""
    groups = defaultdict(list)
    for i, (body, question) in enumerate(pairs):
        original = parse(body)
        complete = parse(body+" "+question)
        if not complete or not original or complete.words[:len(original.words)] != original.words:
            raise ValueError("Unreadable source")
        if original.values == complete.values:
            groups[original.words].append(i)

    order = [(i, i) for i in range(len(pairs))]
    contrasts = []
    for group in groups.values():
        for i, j in combinations(group, 2):
            if pairs[i][1] == pairs[j][1]:
                continue
            contrasts.append((i, j))
            order.extend(((i, j), (j, i)))
    return contrasts, order


def exclusion(keys, values):
    if None in keys:
        return "uncertified"
    if keys[0] == keys[1]:
        return "same key"
    plans = [Program.decode(k) for k in keys]
    if any(max(plan.left, plan.right) >= len(row) for row in values for plan in plans):
        return "question operand"
    for row in values:
        a, b = (plan.execute(row, Python) for plan in plans)
        if a is None or b is None or a < 0 or b < 0:
            return "invalid"
        if a == b:
            return "tied"
    return None


def check(keys, guesses):
    """Guesses in row-major order with a history per row and a request per column."""
    a, b, c, d = guesses
    left, right = keys
    return dict(attempted=None not in guesses, originals=(a, d) == keys,
                exact=guesses == (left, right, left, right),
                invariant=(a is not None and a == b) or (c is not None and c == d))


def compare(cases, pairs, targets, choices):
    summary, excluded, groups = {}, Counter(), defaultdict(set)
    histories, originals = set(), set()
    for i, j in cases:
        keys = targets[i].target, targets[j].target
        x, y = parse(pairs[i][0]), parse(pairs[j][0])
        failure = exclusion(keys, (x.values, y.values))
        if failure:
            excluded[failure] += 1
            continue
        kind = relation(*keys)
        originals.update((i, j))
        histories.add(x.words)
        groups[kind].add(x.words)
        stats = summary.setdefault(kind, Counter())
        stats["pairs"] += 1
        result = check(keys, tuple(choices[h, q] for h in (i, j) for q in (i, j)))
        stats.update(result)
        # A positional key on the crossed history can lose uniqueness by value.
        repeated = any(v.count(v[slot]) > 1 for v, key in ((x.values, keys[1]), (y.values, keys[0]))
                       for slot in key[1:])
        stats["repeated"] += repeated
        stats["repeated_exact"] += repeated and result["exact"]
    if sum(excluded.values()) + sum(r["pairs"] for r in summary.values()) != len(cases):
        raise ValueError("Lost comparison")
    for kind, stats in summary.items():
        stats["groups"] = len(groups[kind])
    return dict(excluded=excluded, contrasts=summary, unique_groups=len(histories), unique_rows=len(originals))


def run():
    pairs, labels, _ = public.schedule()
    cases, order = schedule(pairs)
    methods, _ = wide.replay.reader.compose()
    instructions = [[pairs[i][0], pairs[j][1]] for i, j in order]
    captures = {}
    for mode in ("turn", "inferred", "add"):
        instance = wide.Trial(methods["inferred"], mode)
        instance.reply(trial.loss.whole_chat.QUESTION)
        captures[mode] = [trial.session(instance, lines) for lines in instructions]

    targets, _ = wide.equations.public_rows()
    prior = json.loads((ROOT/"turn_operands.json").read_bytes())
    if prior["source"] != public.public.PINS["SVAMP"][2]:
        raise ValueError("Changed evaluation archive")
    for (body, _), target, label in zip(pairs, targets, labels, strict=True):
        if target.body != parse(body).words or target.answer != label:
            raise ValueError("Changed target order")
    reports = {}
    for name, rows in captures.items():
        scores = public.score(rows[:len(pairs)], pairs, labels, fallback=trial.grade.FALLBACK)
        if scores["answers"] != prior["methods"][name]["answers"]:
            raise ValueError("Original transcript changed")
        choices = {}
        for row, lines, (i, j) in zip(rows, instructions, order, strict=True):
            if (row["input"] != public.history.digest(lines) or
                    row["replies"][0] != rows[i]["replies"][0]):
                raise ValueError("Changed history")
            choices[i, j] = selected(row, lines[0], parse(lines[0]).values)
        reports[name] = dict(answers=scores["answers"], decisions=public.history.digest(list(choices.values())),
                             **compare(cases, pairs, targets, choices))
    return dict(source=prior["source"], pairs=len(cases), histories=len(order),
                order=public.history.digest(order), methods=reports)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
