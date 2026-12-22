"""Matched training only. Move qualifications without changing the words (ADR 0070)."""

from collections import Counter
from hashlib import sha256
from random import Random

import numpy as np

from label_binding import KINDS, ROLES, fields
from owned import request
from train_labels import FAMILIAR, OWNERS, invented
from train_quantity_target import group

ARMS = ("passage", "measurement")


def context(rng, subject, amount, labelled):
    """Four direct statements, with the first and last describing the capacity."""
    pick = rng.choice
    intro = pick((f"for {subject}", f"on {subject}", f"in the log for {subject}",
                  f"regarding {subject}", f"as for {subject}", f"with {subject}"))
    if not labelled:
        limits = (f"the capacity is {amount}", f"the maximum is {amount}",
                  f"it can hold at most {amount}", f"the limit is {amount}",
                  f"it holds up to {amount}", f"it takes {amount} to fill it")
        counts = (f"the current count is {amount}", f"there are {amount} inside",
                  f"it now contains {amount}", f"it has {amount} in it today",
                  f"the count is {amount}", f"it holds {amount} right now")
        a, b = rng.sample(limits, 2)
        c, d = rng.sample(counts, 2)
        return [(intro+", ", x) for x in (a, c, d, b)]
    a, b = rng.sample(FAMILIAR, 2) if rng.randrange(2) else (invented(rng), invented(rng))
    if a == b:
        return None
    roles = pick((("capacity", "count"), ("maximum", "current count"),
                  ("limit", "count"), ("maximum capacity", "current contents")))
    label = pick(("tag", "heading", "label", "field", "mark", "column", "line"))
    form = pick(("where {p} means {x} and {q} means {y}",
                 "with {p} for {x} and {q} for {y}",
                 "where the {x} is under {p} and the {y} under {q}",
                 "with {x} marked {p} and {y} marked {q}",
                 "where {p} denotes {x} and {q} denotes {y}",
                 "using {p} to show {x} and {q} to show {y}",
                 "where {x} uses {p} and {y} uses {q}"))
    value = pick((f"the {a} {label} reads {amount}", f"the {label} for {a} says {amount}",
                  f"the figure for {a} is {amount}", f"{a} is {amount}",
                  f"the value under {a} is {amount}", f"the {a} entry lists {amount}",
                  f"{amount} is written next to {a}", f"the number beside {a} is {amount}"))
    return [(intro+", "+form.format(p=p, q=q, x=x, y=y)+", ", value)
            for p, q in ((a, b), (b, a)) for x, y in (roles, roles[::-1])]


def situation(rng, labelled):
    pick = rng.choice
    owner, speaker = rng.sample(OWNERS, 2)
    name, unit = invented(rng), pick(("beans", "cards", "pens", "pebs", "stones", "balls", "crates"))
    number = str(rng.randint(3, 40))
    subject = pick((f"{owner}'s {name}", f"the {name} belonging to {owner}",
                    f"the {name} of {owner}", f"the {name} owned by {owner}"))
    direct = context(rng, subject, f"{number} {unit}", labelled)
    if not direct:
        return None
    clauses = (
        pick(("it is false that", "I deny that", "it isn't true that", "I reject the claim that",
              "it is incorrect that", "it's not true that", "I disagree that")),
        pick(("perhaps", "I think", "I am unsure whether", "maybe", "it may be that",
              "I suspect", "I am not sure if", "it is possible that", "I wonder whether")),
        pick(("suppose", "assume that", "imagine", "let's pretend", "just assume",
              "say for now that", "suppose for a moment that", "hypothetically,")),
        pick((f"{speaker} says", f"{speaker} tells me that", f"according to {speaker},",
              f"{speaker} reports that", f"{speaker} said", f"{speaker} claims that",
              f"{speaker} insists", f"{speaker} told me")))
    detail = pick(("", "", "", "I am not sure it's sunny.", "The room is not open.",
                   "Perhaps the door is green.", "Imagine we're outside.", "It might rain.",
                   "Suppose the shop is open.", "It isn't cold.", "The light may be off.",
                   "If it rains we can stay.", "I don't know if it's late.", "The walls are white."))
    front = bool(rng.randrange(2))

    def example(part, kind, modifier="", inside=False):
        intro, value = part
        prefix = modifier+" " if modifier else ""
        line = (intro+prefix if inside else prefix+intro)+value+"."
        line = line[0].upper()+line[1:]
        text = " ".join((detail, line) if front else (line, detail)).strip()
        turn = request(text)
        words = (name, unit, number, owner.casefold())
        if kind == "report":
            words += (speaker.casefold(),)
        if (not turn or len(turn.quantities) != 1 or len(set(words)) != len(words)
                or any(turn.tokens.count(w) != 1 for w in words)):
            return None
        slots = tuple(turn.tokens.index(w) for w in words)
        return turn, KINDS.index(kind), slots+(-1,)*(len(ROLES)-len(words))

    samples = [example(part, "direct") for part in direct]
    rows = [(a, a) for a in samples]
    for kind, modifier in zip(KINDS[2:], clauses, strict=True):
        part = pick((direct[0], direct[3]))
        rows.append((example(part, kind, modifier), example(part, kind, modifier, True)))
    if any(not a or not b for a, b in rows):
        return None
    for (a, i, x), (b, j, y) in rows:
        if (i != j or Counter(a.tokens) != Counter(b.tokens)
                or [a.tokens[k] for k in x if k >= 0] != [b.tokens[k] for k in y if k >= 0]):
            raise AssertionError("Different words or supervision across arms")
    unrelated = group(rng, keep_requests=True)
    if not unrelated:
        return None
    for t in rng.sample(unrelated, 4):
        skip = t, KINDS.index("skip"), (-1,)*len(ROLES)
        rows.append((skip, skip))
    return rows


def pairs(n=4800):
    rng = Random(70001)
    accepted = 0
    for _ in range(6*n):
        rows = situation(rng, accepted % 2 == 0)
        if rows:
            yield from rows
            accepted += 1
            if accepted == n:
                return
    raise ValueError("Too few matched groups")


def arrays(vocab, english, n=4800):
    sets = {}
    rows = list(pairs(n))
    for i, arm in enumerate(ARMS):
        x = np.asarray([fields(pair[i][0], vocab, english) for pair in rows], dtype="<i2")
        y = np.asarray([[pair[i][1], *pair[i][2]] for pair in rows], dtype="<i2")
        seen, conflicts = {}, set()
        for row, label in zip(x, y, strict=True):
            key, target = row.tobytes(), label.tobytes()
            if seen.setdefault(key, target) != target:
                conflicts.add(key)
        checksum = sha256(x.tobytes())
        checksum.update(y.tobytes())
        sets[arm] = x, y, dict(digest=checksum.hexdigest(), distinct=len(seen), conflicts=len(conflicts),
                              counts=np.bincount(y[:, 0], minlength=len(KINDS)).tolist())
    return sets
