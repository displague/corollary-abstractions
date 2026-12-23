"""Score frozen quantity-to-noun positions without using them as chat answers."""
from collections import Counter
import json
from statistics import median
from time import perf_counter_ns

import torch

from experiments.owner_choice import learn, plain
from . import contrast_score, counted_panels, counted_ud, initial_facts, live, observer_vote
from .counted_panels import Roles


INPUTS = "85cd77ba329aaf80dbb84f91585f9189f134d1a10b8b6655f6b933ae467b7ff4"
LABELS = "9cda58b02457def03e893f64fb2bfb728ad306a68e350573cec1c50b336e6f38"


def amount(tokens):
    index, = [i for i, t in enumerate(tokens, 1) if t.isdecimal()]
    return index


def project(pairs, labels, fresh):
    if len(pairs) != 16 or any(len(p) != 2 for p in pairs):
        raise ValueError("Incomplete paired study")
    rows = []
    for sentence, label in zip((s for p in pairs for s in p), labels, strict=True):
        tokens = tuple(learn.tokenize(sentence))
        if not 0 < len(tokens) < learn.WIDTH:
            raise ValueError("Unexpected length")
        if fresh:
            owner, container, item, kind = label
        else:
            owner, kind, item = label
            container = None
        if kind not in ("now", "limit"):
            raise ValueError("Invalid kind")
        words = (owner, container, item) if fresh else (owner, item)
        if len(set(words)) != len(words) or any(not w.isalpha() or tokens.count(w) != 1 for w in words):
            raise ValueError("Unresolved role")
        rows.append((tokens, Roles(kind, tokens.index(owner)+1, tokens.index(container)+1 if fresh else None,
                                   tokens.index(item)+1, amount(tokens))))
    return rows


def masked(tokens):
    return tuple(t.lower() if not t.isdecimal() else None for t in tokens)


def fresh_checks(rows):
    counts = Counter()
    for (a, x), (b, y) in zip(rows[::2], rows[1::2], strict=True):
        counts["same_owner"] += a[x.owner-1] == b[y.owner-1]
        counts["same_container"] += a[x.box-1] == b[y.box-1]
        counts["same_quantity"] += a[x.n-1] == b[y.n-1]
        counts["same_kind"] += x.kind == y.kind
        counts["changed_item"] += a[x.item-1] != b[y.item-1]
        counts["intervening"] += x.item > x.n+1 or y.item > y.n+1
        counts["different_offset"] += x.item-x.n != y.item-y.n
    counts["unique_sentences"] = len({masked(t) for t, _ in rows})
    counts["box_after_amount"] = sum(x.box > x.n for _, x in rows)
    return dict(counts)


def controls(tokens):
    first = amount(tokens)
    suffix = next((i for i, word in enumerate(tokens, 1)
                   if i > first and word.isalpha() and word.lower().endswith("s")), None)
    return {**contrast_score.controls(tokens), "suffix": suffix}


def count(values, *, paired=False):
    n = len(values)
    right = values.count(True)
    missed = values.count(None)
    out = dict(total=n, right=right, wrong=n-right-missed, abstained=missed)
    if paired:
        out["both"] = sum(a is True and b is True for a, b in zip(values[::2], values[1::2], strict=True))
    return out


def score(rows, predictions, *, paired, roles):
    pairs = list(zip(rows, predictions, strict=True))
    hits = [p.item == x.item if p.item else None for (_, x), p in pairs]
    result = dict(item=count(hits, paired=paired))
    for key, adjacent in (("adjacent", True), ("other", False)):
        result[key] = count([hit for hit, ((_, x), _) in zip(hits, pairs, strict=True)
                             if (x.item == x.n+1) == adjacent])
    if roles:
        for role in roles:
            result[role] = count([getattr(x, role) == getattr(p, role) if getattr(p, role) else None
                                  for (_, x), p in pairs], paired=paired)
        if "box" in roles:
            for key, fields in (("both_roles", ("item", "box")), ("all", ("item", *roles))):
                result[key] = count([all(getattr(p, f) == getattr(x, f) for f in fields)
                                     if all(getattr(p, f) for f in fields) else None
                                     for (_, x), p in pairs], paired=paired)
    return result


def benchmark(rows, panel):
    # Reuse tokenization, but include the actual ID and shape encoding in both calls.
    inputs = [t for t, _ in rows]
    panel(inputs[0])
    panel.reference(inputs[0])
    times = {"rust": [], "torch": []}
    calls, retries = panel.calls, panel.fallbacks
    for i in range(5):
        for j, tokens in enumerate(inputs):
            order = (("rust", panel), ("torch", panel.reference))
            if (i+j) % 2:
                order = order[::-1]
            answers = []
            for name, reader in order:
                start = perf_counter_ns()
                answer = reader(tokens)
                times[name].append(perf_counter_ns()-start)
                answers.append(answer)
            if answers[0] != answers[1]:
                raise ValueError("Changed timed output")
    return dict(calls=panel.calls-calls, retries=panel.fallbacks-retries,
                median_us={key: median(t)/1e3 for key, t in times.items()},
                total_ms={key: sum(t)/1e6 for key, t in times.items()})


def run():
    first, second = (live.read("counted_key"+side+".json", LABELS) for side in ("1", "2"))
    if first != second:
        raise ValueError("Annotation disagreement")
    fresh = project(live.read("counted_lines.json", INPUTS), first, True)
    opened = project(live.read("contrast_lines.json", contrast_score.INPUTS),
                     live.read("contrast_first.json", contrast_score.LABELS), False)
    train, _ = counted_ud.load("train")
    known = {masked(t) for t, _ in train}
    data, stats = counted_ud.load("dev")
    dev = [(tokens, Roles(item=head, n=amount(tokens))) for tokens, head in data]
    unseen = [r for r in dev if masked(r[0]) not in known]
    panels = counted_panels.readers()
    old = contrast_score.panel(initial_facts.load("joint"))
    report = {}
    for cohort, rows in (("opened", opened), ("fresh", fresh), ("dev", dev), ("dev_unseen", unseen)):
        paired = cohort in ("opened", "fresh")
        role_names = ("kind", "owner", "n") if paired else ("n",)
        if cohort == "fresh":
            role_names += ("box",)
        lines = [" ".join(t) for t, _ in rows]
        if any(tuple(learn.tokenize(s)) != t for s, (t, _) in zip(lines, rows, strict=True)):
            raise ValueError("Parity probe changed the tokens")
        methods = {}
        for name, reader in panels.items():
            roles = ("n",) if name.split("-")[0] == "ewt" else role_names
            predictions = [reader(t) for t, _ in rows]
            methods[name] = score(rows, predictions, paired=paired, roles=roles)
        for name in ("first", "last", "suffix", "prior_box"):
            guesses = [Roles(item=old(t).box if name == "prior_box" else controls(t)[name]) for t, _ in rows]
            methods[name] = score(rows, guesses, paired=paired, roles=())
        parity = {k: observer_vote.compare(p, lines) for k, p in {**panels, "prior_box": old}.items()
                  if isinstance(p, observer_vote.Fused) and lines}
        report[cohort] = dict(methods=methods, parity=parity)
    return dict(pins=counted_panels.PINS, inputs=INPUTS, labels=LABELS, checks=fresh_checks(fresh),
                dev_filter=stats, overlap=len(dev)-len(unseen), groups=report,
                timing=benchmark(fresh, panels["modified"]))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
