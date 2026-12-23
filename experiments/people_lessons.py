"""Offline supervision for named shares of an active proportional problem.

Predict 8,000 to 10,000 distinct messages after masking people and numbers,
including at least 3,000 two-amount allocations with a third person present.
Predict all six ordered pairs of distinct recipients for a fixed roster,
with over 800 contrasts that keep every name and number in the same order.

Roles below are local to a draft. Each group draws a scene, literals and
spellings together so a change of grammar can change the gold links while
all those facts stay fixed. The reader gets no generator or name list.
"""
from itertools import permutations, product
from random import Random
import re

if __package__:
    from .portion_lessons import _SCENES
else:
    from portion_lessons import _SCENES


_NAMES = ("Nivra", "Olven", "Rudel", "Zarla")
_IGNORE = "ignore"
_PEOPLE = ("{p}", "{q}", "{r}")


def _allocate(text, *owners):
    return text, "allocate", owners


def _other(text, action):
    return text, action, (_IGNORE,) * len(re.findall(r"{(?:a|b|c|total)}", text))


def _roles(x, y, n, s="{s}"):
    """Same two mentions in order. The left clause awards x, the right y."""
    return (
        (f"{x} asks {y} for {n} {s}", f"{x} gives {y} {n} {s}"),
        (f"{x} gets {n} {s} from {y}", f"{x} gives {n} {s} to {y}"),
        (f"{x} is assigned {n} {s} by {y}", f"{x} assigns {n} {s} to {y}"),
        (f"{x} takes {n} {s} as {y} watches", f"{x} saves {n} {s} for {y}"),
        (f"{x} gets {n} {s} according to {y}", f"{x} sets {n} {s} aside for {y}"),
        (f"{x} takes {n} {s} from {y}", f"{x} leaves {n} {s} for {y}"),
        (f"{x} keeps {n} {s} with {y} watching", f"{x} reserves {n} {s} for {y}"),
        (f"{x} receives {n} {s} from {y}", f"{x} hands {n} {s} to {y}"),
        (f"{x} requests {n} {s} from {y}", f"{x} puts {n} {s} under {y}'s name"),
        (f"{x} will handle {n} {s} while {y} checks", f"{x} will save {n} {s} for {y}"),
        (f"{x} has {n} {s} on {y}'s list", f"{x} has {n} {s} set aside for {y}"),
        (f"{x} takes {n} of the {s} as {y} looks on", f"{x} allots {n} of the {s} to {y}"),
        (f"{n} {s} are for {x} according to {y}", f"{n} {s} go from {x} to {y}"),
        (f"{x} gets {n} {s} while {y} waits", f"{x} says {y} gets {n} {s}"),
        (f"{x} takes {n} {s} in front of {y}", f"{x} tells {y} to take {n} {s}"),
    )


def _parts(x, n, s="{s}"):
    return (
        f"{x} gets {n} {s}", f"{x} takes {n} {s}", f"{x} keeps {n} {s}",
        f"{x} will have {n} {s}", f"{x} has {n} of the {s}", f"{x} handles {n} {s}",
        f"{x}'s share is {n} {s}", f"{x} is assigned {n} {s}",
        f"{n} {s} go to {x}", f"{n} {s} are for {x}", f"{n} of the {s} belong to {x}",
        f"{x} will {{verb}} {n} of the {s}",
    )


def _paired():
    """Allow a source, observer or recipient to reappear in either clause."""
    p, q, r = _PEOPLE
    for first in _roles(p, q, "{a}"):
        for x, y in ((p, r), (q, r), (r, p), (r, q)):
            for second in _roles(x, y, "{b}"):
                yield [
                    _allocate(f"{left}. {right}.", u, v)
                    for left, u in zip(first, (p, q))
                    for right, v in zip(second, (x, y))
                    if u != v
                ]
        for single in _parts(r, "{b}"):
            yield [_allocate(f"{clause} and {single}.", owner, r)
                   for clause, owner in zip(first, (p, q))]
            yield [_allocate(f"{single} and {clause}.", r, owner)
                   for clause, owner in zip(first, (p, q))]
        yield [_allocate(f"{clause}.", owner)
               for clause, owner in zip(first, (p, q))]

    # Vary the position of the witness, then vary both recipients after
    # introducing all three names in the same order.
    for left, right in product(_parts(p, "{a}"), _parts(q, "{b}")):
        pair = f"{left} and {right}."
        yield [
            _allocate(pair, p, q),
            _allocate(f"According to {r}, {pair}", p, q),
            _allocate(f"{left} and {r} says {right}.", p, q),
            _allocate(f"{left} and {right} while {r} watches.", p, q),
            *(_allocate(f"{p}, {q} and {r} check the list. " +
                        pair.format_map(_Swap(u, v)), u, v)
              for u, v in permutations(_PEOPLE, 2)),
        ]


class _Swap(dict):
    """Move just the two recipients, leaving all other draft fields intact."""
    def __init__(self, u, v):
        super().__init__(p=u, q=v)

    def __missing__(self, key):
        return "{" + key + "}"


def _short(s="{s}", a="{a}", b="{b}"):
    p, q, r = _PEOPLE
    for verb in ("give", "assign", "allow", "save", "reserve", "leave"):
        for obj in (f"{a} {s}", f"{a} of the {s}", a):
            yield [
                _allocate(f"{verb} {p} {obj} and {q} {b}.", p, q),
                _allocate(f"{r} says to {verb} {p} {obj} and {q} {b}.", p, q),
                _allocate(f"{p} asks {r} to {verb} {q} {obj} and {p} {b}.", q, p),
                _allocate(f"{verb} {p} {obj}.", p),
            ]
    for head in ("", f"{r} says ", f"{r} thinks we should ", f"with {r} watching, "):
        for line in (
            f"{a} {s} for {p} and {b} for {q}", f"{a} for {p}, {b} for {q}",
            f"put {p} down for {a} {s} and {q} for {b}",
            f"set aside {a} {s} for {p} and {b} for {q}",
            f"assign {a} {s} to {p} and {b} to {q}",
            f"give {a} to {p} and {b} to {q}", f"save {a} for {p} and {b} for {q}",
            f"let {p} take {a} {s} and {q} take {b}",
        ):
            yield [_allocate(f"{head}{line}.", p, q)]
    for left in _parts(p, a):
        yield [
            _allocate(f"{left}.", p),
            _allocate(f"{q} says {left}.", p),
            _allocate(f"{q} tells {r} that {left}.", p),
            _allocate(f"{left} while {q} watches.", p),
            _allocate(f"Suppose {left}.", p),
            _allocate(f"What if {left}?", p),
            _allocate(f"Out of {{total}} {s}, {left}.", _IGNORE, p),
        ]
        for right in (f"{q} gets {b}", f"{q} takes {b}", f"{q} has {b}",
                      f"{b} go to {q}", f"{b} are for {q}", f"{q}'s part is {b}"):
            yield [
                _allocate(f"{left} and {right}.", p, q),
                _allocate(f"{r} says {left} and {right}.", p, q),
                _allocate(f"{left} and {right}, according to {r}.", p, q),
                _allocate(f"Of the {{total}} {s}, {left} and {right}.", _IGNORE, p, q),
            ]


def _changes(s="{s}", a="{a}", b="{b}", c="{c}"):
    p, q, r = _PEOPLE
    for share in ("share", "part", "portion", "count", "allotment", "number of {s}"):
        for intro in ("", "actually, ", "on second thought, ", "sorry, ",
                      f"{q} says to ", f"{q} asks {r} to "):
            obj = f"{p}'s {share}"
            yield [
                _allocate(f"{intro}change {obj} from {a} to {b}.", _IGNORE, p),
                _allocate(f"{intro}set {obj} to {b} instead of {a}.", p, _IGNORE),
                _allocate(f"{intro}make {obj} {b}.", p),
                _allocate(f"{intro}correct {obj} to {b}.", p),
            ]
        for left in _parts(q, c):
            yield [
                _allocate(f"{left}. Change {p}'s {share} from {a} to {b}.", q, _IGNORE, p),
                _allocate(f"{p}'s {share} is {b} instead of {a} and {left}.", p, _IGNORE, q),
            ]
    for left in _parts(p, a):
        for right in _parts(p, b):
            yield [
                _allocate(f"I said {left}. Correction, {right}.", _IGNORE, p),
                _allocate(f"{q} said {left} but now {right}.", _IGNORE, p),
            ]
    for item in (f"{b} {s}", f"{b} of the {s}", b):
        for intro in ("", "actually, ", "wait, ", "no, ", f"{q} says "):
            yield [
                _allocate(f"{intro}make it {item} for {p}.", p),
                _allocate(f"{intro}{p} gets {item} instead.", p),
                _allocate(f"{intro}{p} takes {item}, not {a}.", p, _IGNORE),
                _allocate(f"{intro}{item} are for {p}, not {q}.", p),
                _allocate(f"{intro}give {item} to {q} instead of {p}.", q),
            ]


def _queries(x, s="{s}", o="{out}"):
    for count in (f"how many {o}", f"what number of {o}", f"how many of the {o}"):
        for aux, verb in product(("does", "will", "would", "should"),
                                 ("need", "use", "get", "plan for", f"need for the {s}")):
            yield f"{count} {aux} {x} {verb}"
        for tail in (f"for {x}", f"are for {x}", f"go to {x}", f"are needed by {x}",
                     f"are needed for {x}", f"will be needed for {x}", f"belong to {x}"):
            yield f"{count} {tail}"
    for part in ("share", "part", "portion", "allotment", s):
        obj = f"{x}'s {part}"
        for line in (
            f"how many {o} for {obj}", f"how many {o} go with {obj}",
            f"how many {o} would {obj} take", f"how many {o} will {obj} use",
            f"what does {obj} come to in {o}", f"what is the {o} count for {obj}",
            f"for {obj}, how many {o} do we need", f"for {obj}, how many {o} is that",
            f"can you work out the {o} for {obj}", f"what about the {o} for {obj}",
            f"can you tell me how many {o} go with {obj}",
        ):
            yield line


def _questions(s="{s}", o="{out}"):
    p, q, r = _PEOPLE
    for question in _queries(p):
        for head in ("", "and ", "so ", "now ", "in that case, ", "given that split, ",
                     f"{q} asks, ", f"{q} wants to know. ", f"{q} and {r} ask, "):
            yield [(f"{head}{question}?", f"ask:{p}", ())]
        yield [(f"{question} according to {q}?", f"ask:{p}", ())]
    for request in ("tell me", "work out", "find", "calculate", "please check",
                    "can you tell me", "could you figure out", f"tell {q}"):
        for verb in ("needs", "will need", "gets", "will use", "should have", "would use"):
            yield [(f"{request} how many {o} {p} {verb}.", f"ask:{p}", ())]
        for obj in (p, f"{p}'s share", f"{p}'s {s}", f"{p}'s part"):
            yield [(f"{request} the number of {o} for {obj}.", f"ask:{p}", ())]
    for head in ("", "so ", "now ", f"{p} asks, ", f"{p} and {q} ask, "):
        for verb in ("do we need", "will we need", "does that take", "are needed",
                     "will that take", "is that", "would we use"):
            for scope in ("in all", "altogether", "in total", "for the whole order",
                          f"for all the {s}", f"for the full set of {s}", "for everyone"):
                yield [(f"{head}how many {o} {verb} {scope}?", "ask_whole", ())]
        for scope in ("all the {s}", "the whole order", "the original amount", "the entire job"):
            for line in (f"what is the total number of {o} for {scope}",
                         f"how many {o} for {scope}", f"what does {scope} come to in {o}"):
                yield [(f"{head}{line}?", "ask_whole", ())]


def _boundaries(s="{s}", o="{out}", a="{a}", b="{b}", c="{c}"):
    p, q, r = _PEOPLE
    for head in ("", "actually, ", "wait, ", "this time, ", "instead, ",
                 f"{p} says to ", f"{p} tells {q} to ", f"{r} asks {q} to "):
        for obj in ("the total", "the whole order", "the original quantity",
                    f"the total number of {s}", "the full amount", "the group size"):
            for line in (f"change {obj} to {a} {s}", f"set {obj} to {a}",
                         f"change {obj} from {b} to {a}", f"make {obj} {a} {s} instead"):
                yield [_other(f"{head}{line}.", "pass")]
        for line in (f"use {a} {o} for every {b} {s}", f"use {a} {o} per group",
                     f"change the rate to {a} {o} per {b} {s}", f"make it {a} {s} in total",
                     f"start over with {a} {s} altogether", f"double the whole order",
                     f"multiply {a} by {b}", f"divide {a} by {b}"):
            yield [_other(f"{head}{line}.", "pass")]
    for intro in ("New question. ", "Different problem. ", "Let's switch topics. ", "Start over. "):
        for person in (p, f"{q} says {p}", f"according to {q}, {p}"):
            for line in (
                f"{person} has {a} {{other}} and buys {b} more. How many now?",
                f"{person} sells {b} of {a} {{other}}. How many are left?",
                f"{person} needs {a} {{unit}} for {b} {{other}}. How many {{unit}} for {c} {{other}}?",
                f"{person} has {a} {{other}}. {r} has {b}. How many altogether?",
                f"{person} wants to know what {a} plus {b} is.",
            ):
                yield [_other(intro + line, "pass")]

    for head in ("I'm not sure whether", "we haven't decided if", "nobody knows if",
                 f"{q} isn't sure whether", f"{r} asks {q} whether", "it's unclear if"):
        for left in _parts(p, a):
            yield [_other(f"{head} {left}.", "unclear")]
        for pair in _roles(p, q, a):
            for clause in pair:
                yield [_other(f"{head} {clause}.", "unclear")]
    for head in ("", "actually, ", "so far, ", f"{q} says ", f"{q} tells {r} that "):
        for obj in (f"{a} {s}", f"{a} of the {s}", f"those {a} {s}"):
            for line in (
                f"{p} doesn't get {obj}", f"{p} never asked for {obj}",
                f"{p} might get {obj}", f"{p} won't take {obj}", f"{obj} aren't for {p}",
                f"{obj} could go to {p} or {q}", f"{obj} are unassigned",
                f"it's unclear who gets {obj}", f"{p} and {r} might split {obj}",
                f"{p} saw {obj}", f"{p} counted {obj}", f"{p} mentioned {obj}",
            ):
                yield [_other(f"{head}{line}.", "unclear")]
        for line in (
            f"{p} is watching", f"{p} is here", f"{p} is on the list",
            f"{p} checked the numbers", f"{p} knows about the {s}", f"{p} counted the {o}",
            f"{p} and {q} are waiting", f"{p} talked to {q}", f"{p} asked about the {s}",
            f"{p} may take {a} or {b} {s}", f"{p} has yet to choose between {a} and {b} {s}",
        ):
            yield [_other(f"{head}{line}.", "unclear")]
    for head in ("", "so ", "now ", f"{r} asks, "):
        for line in (
            f"should {p} get {a} or {b} {s}", f"should {a} {s} go to {p} or {q}",
            f"who takes {a} {s}, {p} or {q}", f"does {p} get {a} or does {q}",
            f"how many {o} for {p} and {q} together", f"how many {o} for {p} or {q}",
            f"how many {o} for {p} and how many for {q}",
        ):
            yield [_other(f"{head}{line}?", "unclear")]


def lessons():
    """Yield (message, active input unit, output unit, action, digit links)."""
    rng = Random(14973)
    for family in (_paired, _short, _changes, _questions, _boundaries):
        for group in family():
            (s, out, verb), (other, unit, _) = rng.sample(_SCENES, 2)
            p, q, r = rng.sample(_NAMES, 3)
            a, b, c = rng.sample(range(2, 33), 3)
            fields = dict(s=s, out=out, verb=verb, other=other, unit=unit,
                          p=p, q=q, r=r, a=a, b=b, c=c, total=a+b+c+5)
            for text, action, links in group:
                raw = text.format(**fields)
                yield (raw[:1].upper() + raw[1:], s, out, action.format(**fields),
                       tuple(link.format(**fields) for link in links))
