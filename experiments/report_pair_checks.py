"""Reconstruct the source-pair search, independently of the grading keys."""
from collections import Counter
from functools import lru_cache
from itertools import product, combinations
import json

import action_checks
from route_checks import audit_path, index, require, tokens, word


@lru_cache(maxsize=1)
def predicate_lines():
    first = {}
    for line, raw in enumerate(action_checks.corpus(), 1):
        f = raw.split("\t")
        if len(f) == 10 and f[0].isdigit() and f[1].isalpha() and f[3] in ("VERB", "AUX"):
            first.setdefault((f[1].lower(), f[3]), line)
    return {form: first.get((form, "VERB"), first.get((form, "AUX")))
            for form, (n, total) in action_checks.supports().items()
            if n >= 2 and n * 2 > total}


def predicates(rows, links, side, known):
    def between(owner, mark):
        a, b = sorted((owner, mark))
        return [s for s, v in rows[a[0]].items()
                if a[2] <= s[1] and s[2] <= b[1] and v.isalpha()]
    x, y = [between(links[i], links[2+(i ^ side)]) for i in (0, 1)]
    return [[list(a), list(b), known[word(rows, a).lower()]] for a, b in product(x, y)
            if word(rows, a).lower() == word(rows, b).lower() and word(rows, a).lower() in known]


def answer(rows, path, heads, links, side):
    measurements = sorted(zip((heads[i] for i in path["heads"]), path["via"]),
                          key=lambda item: item[0]["number"])
    rate = int(word(rows, heads[path["rate"]]["number"])) if path["rate"] is not None else 1
    claims = []
    for i in (0, 1):
        head, via = measurements[i ^ side]
        source = head["number"]
        amount = int(word(rows, source))
        factor = rate if via else 1
        result = amount * factor
        if not 0 < result < 2**64 or divmod(result, factor) != (amount, 0):
            return None
        claims.append([list(links[i]), source, result, via])
    return claims


def gather(rows, path, heads, known):
    context = [r for r in rows[:-1] if not any(v.isascii() and v.isdigit() for v in r.values())]
    counts = Counter(v.lower() for r in context for v in r.values())

    def title(v):
        return len(v) > 1 and v.isalpha() and v[0].isupper() and all(c.islower() for c in v[1:])

    def titles(r):
        return [s for s, v in r.items() if title(v) and counts[v.lower()] >= 2]

    targets = titles(rows[-1])
    measures = sorted((heads[i] for i in path["heads"]), key=lambda h: h["number"])
    left, right = [titles(rows[h["number"][0]]) for h in measures]
    peers = sorted({v.lower() for r in context for v in r.values() if title(v)})
    result = dict(gap=None, groups=0, windows=0, readings=[], pairs=[], supported=[])
    if max(map(len, (targets, left, right, peers))) > 32:
        return dict(result, gap="inventory")
    for target, x, y, peer in product(targets, left, right, peers):
        names = [word(rows, a).lower() for a in (target, x, y)]
        roles = [names[0], peer, *names[1:]]
        if len(set(roles)) != 4 or counts[peer] < 2:
            continue
        if result["groups"] == 32:
            return dict(result, gap="groups")
        result["groups"] += 1
        group = []
        for r in context:
            projected = [s for s, v in r.items() if v.lower() in roles]
            for offset in range(len(projected)-3):
                if result["windows"] == 128:
                    return dict(result, gap="windows")
                result["windows"] += 1
                window = projected[offset:offset+4]
                slots = [roles.index(r[s].lower()) for s in window]
                if set(slots) != set(range(4)) or any(a//2 == b//2 for a, b in zip(slots, slots[1:])):
                    continue
                links = [window[slots.index(i)] for i in range(4)]
                side, _ = action_checks.alignment(links)
                group.append((window, links, side))
        intervals = []
        for window, links, side in group:
            idx = len(result["readings"])
            evidence = predicates(rows, links, side, known)
            reading = dict(target=list(target), marks=[list(x), list(y)], links=list(map(list, links)),
                           side=side, predicates=evidence, answers=answer(rows, path, heads, links, side))
            result["readings"].append(reading)
            intervals.append((idx, window[0], window[-1]))
        for (i, _, last), (j, first, _) in combinations(intervals, 2):
            if last >= first:
                continue
            if len(result["pairs"]) == 64:
                return dict(result, gap="pairs")
            if all(result["readings"][k]["predicates"] for k in (i, j)):
                result["supported"].append(len(result["pairs"]))
            result["pairs"].append([i, j])
    return result


def audit(history, row, reports, *, external):
    rows = tokens(history)
    graph = row["routes"]
    selected = graph["selected"]
    expected = dict(gap="route", groups=0, windows=0, readings=[], pairs=[], supported=[])
    if selected is not None and not graph["incomplete"]:
        require(index(selected, len(graph["paths"])), "invalid report route")
        path = graph["paths"][selected]
        audit_path(rows, row["pool"], path, external)
        known = predicate_lines() if external else {}
        for reading in reports["readings"]:
            for a, b, line in reading["predicates"]:
                form = word(rows, a).lower()
                require(form == word(rows, b).lower() and type(line) is int and line > 0,
                        "invalid predicate evidence")
                if external:
                    require(known.get(form) == line, "changed report predicate witness")
                    action_checks.witness(history, a, line, lambda f: f[3] in ("VERB", "AUX"))
                    action_checks.witness(history, b, line, lambda f: f[3] in ("VERB", "AUX"))
                else:
                    # Without the corpus we can check completeness for cited
                    # forms, but cannot detect a globally omitted form.
                    require(known.setdefault(form, line) == line, "inconsistent predicate witness")
        expected = gather(rows, path, row["pool"]["heads"], known)
    complete = expected["gap"] is None
    expected["structure"] = 0 if complete and len(expected["pairs"]) == 1 else None
    expected["grammar"] = expected["supported"][0] if complete and len(expected["supported"]) == 1 else None
    expected["ask"] = None
    if expected["structure"] is not None:
        a, b = [expected["readings"][i] for i in expected["pairs"][0]]
        if a["side"] != b["side"]:
            name = word(rows, a["target"])
            first, second = [word(rows, r["marks"][r["side"]]) for r in (a, b)]
            expected["ask"] = f"Which report should I use for {name}, the one assigning {first} or the one assigning {second}?"
    # JSON equality distinguishes booleans from integer indices and counts.
    require(json.dumps(reports, sort_keys=True) == json.dumps(expected, sort_keys=True),
            "changed report search, calculation or selection")
