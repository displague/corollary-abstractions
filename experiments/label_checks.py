"""Blind assignment checks and diagnostics for ADR 0067. No use in the chat reader."""

from collections import Counter

import numpy as np

from label_reader import SEEDS, encode
from owned import request
from quantity_positions import LABELS, ceiling, chat_run, position, prediction_counts, quartet
from quantity_target import majority


def assignment(case):
    """Check that swapping just the tags changes the intended assignment, not the number."""
    facts, question = quartet(case)
    a, b = case["tags"]
    if not (a != b and a.isalpha() and b.isalpha() and a.islower() and b.islower()):
        raise ValueError("Invalid tag names")
    turns = [request(f.text) for f in facts]
    for turn in turns:
        if (len(turn.quantities) != 1 or turn.tokens.count(a) != 2 or turn.tokens.count(b) != 1):
            raise ValueError("Expected a repeated tag and one unambiguous measurement")
    original = turns[0]
    n = original.quantities[0][0]
    first = n < min(original.tokens.index("capacity"), original.tokens.index("count"))
    last = n > max(original.tokens.index("capacity"), original.tokens.index("count"))
    if not (first or last):
        raise ValueError("Interleaved measurement")
    for i in (0, 1):
        old, new = turns[i].tokens, turns[i+2].tokens
        diffs = [j for j in range(len(old)) if old[j] != new[j]]
        if (len(diffs) != 2 or {old[j] for j in diffs} != {a, b}
                or any(new[j] != old[k] for j, k in zip(diffs, reversed(diffs)))):
            raise ValueError("Expected only a tag swap")
        selector, = (j for j, w in enumerate(old) if w == a and j not in diffs)
        roles = [*diffs, old.index("capacity"), old.index("count")]
        if (first and max(n, selector) >= min(roles)) or (last and min(n, selector) <= max(roles)):
            raise ValueError("Selector and assignments out of order")
    return (facts, question), "first" if first else "last"


def align(turn, tags):
    """Diagnostic only. Grant the two tag identities but no tag-to-noun mapping."""
    words = turn.tokens
    roles = sorted((words.index(w), meaning) for w, meaning in (
        ("capacity", "capacity"), ("count", "contents")))
    locations = [i for i, w in enumerate(words) if w in tags]
    if len(locations) != 3 or len(set(words[i] for i in locations)) != 2:
        raise ValueError("Unexpected tags")
    selector = locations.pop(0 if turn.quantities[0][0] < roles[0][0] else -1)
    rank, = (j for j, i in enumerate(locations) if words[i] == words[selector])
    distance = [abs(i-locations[rank]) for i, _ in roles]
    nearest = None if distance[0] == distance[1] else roles[distance.index(min(distance))][1]
    return roles[rank][1], nearest


def granted(groups, turns):
    ordered, near = {}, {}
    for group, cases in groups.items():
        for i, c in enumerate(cases, 1):
            key = group+str(i)
            both = [align(t, frozenset(c["tags"])) for t in turns[key]]
            ordered[key], near[key] = (list(row) for row in zip(*both, strict=True))
    return {k: dict(rows=rows, counts=prediction_counts(rows))
            for k, rows in (("order", ordered), ("nearest", near))}


def prepare(groups, fresh):
    expected = {"bo", "bp"} if fresh else {"bm", "bn"}
    if set(groups) != expected or any(len(g) != 12 for g in groups.values()):
        raise ValueError("Incomplete evaluation")
    tasks, order = {}, {}
    for group, cases in groups.items():
        for i, c in enumerate(cases, 1):
            key = group+str(i)
            if fresh:
                tasks[key], order[key] = assignment(c)
            else:
                tasks[key] = quartet(c)
    turns = {k: [request(f.text) for f in fs] for k, (fs, _) in tasks.items()}
    return tasks, turns, order


def controls(turns):
    nouns = {"capacity": "capacity", "count": "contents"}
    positions = {k: [(t.tokens.index("capacity"), t.tokens.index("count"), t.quantities)
                     for t in items] for k, items in turns.items()}
    bags = {k: [tuple(sorted(t.tokens)) for t in items] for k, items in turns.items()}
    predictions = {k: [position(t, nouns) for t in items] for k, items in turns.items()}
    return dict(positions=ceiling(positions), bag=ceiling(bags), votes=prediction_counts(predictions))


def slices(turns, order):
    groups = sorted({k[:2] for k in turns})
    subsets = {g: [k for k in turns if k.startswith(g)] for g in groups}
    for group in groups:
        for tag in ("first", "last"):
            keys = [k for k in subsets[group] if order.get(k) == tag]
            if keys:
                subsets[group+"_"+tag] = keys
    return subsets


def raw(turns, nets, pool, subsets):
    proposals = {str(s): {} for s in SEEDS}
    proposals["panel"] = {}
    codes = {}
    seen = 0
    for key, items in turns.items():
        m = nets[0]
        codes[key] = [np.asarray(encode(t.tokens, m.vocab, m.arm, m.english), dtype="<i2").tobytes()
                      for t in items]
        seen += sum(c in pool for c in codes[key])
        for seed, net in zip(SEEDS, nets, strict=True):
            proposals[str(seed)][key] = [net.classify(t) for t in items]
        proposals["panel"][key] = [majority([proposals[str(s)][key][j] for s in SEEDS])
                                   for j in range(4)]
    out = {}
    for group, keys in {"all": list(turns), **subsets}.items():
        stats = {seed: prediction_counts({k: votes[k] for k in keys}) for seed, votes in proposals.items()}
        out[group] = dict(bound=ceiling({k: codes[k] for k in keys}), stats=stats)
    return dict(groups=out, rows=proposals, seen=seen)


def paired_chat(make, tasks):
    result = chat_run(make, tasks)
    counts = Counter()
    for key, family in result["rows"].items():
        a, b, c, d = [r["complete"] for r in family]
        counts["noun_pairs"] += int(a and b)+int(c and d)
        counts["assignment_pairs"] += int(a and c)+int(b and d)
        counts[key[:2]+"_complete"] += a+b+c+d
        for label, item in zip(LABELS, family, strict=True):
            row = item["row"]
            counts[label+"_unauthorized"] += row["unsafe"]
            counts["wrong_claim"] += row["decision"] is not None and not row["exact"]
            counts["unsupported_speaker"] += row["attributed"] or item["question"]["attributed"]
    result["counts"].update(counts)
    return result
