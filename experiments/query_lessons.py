"""Extra offline lessons for a conversation about proportional shares.

Prediction before fitting: at least 3,000 distinct token sequences, with
at least 500 pairs that require different actions or quantity links after
only the personal pronouns change. Expect the ordered reader to beat the
person-blind reader on questions about individual shares. A harder case
for both should be a speaker mentioning someone else's share last.

Only the cast and the active units come from the earlier lessons. Questions
ask for output counts. A new number of input units belongs in an allocation
or correction, never in a question about an established share.
"""
from itertools import product
from random import Random
import re

from portion_lessons import _OTHER, _PARTNER, _SCENES, _USER


_PAIRS = ((_USER, _PARTNER), (_PARTNER, _USER))
_INTRO = (
    "Can you tell me", "Do you know", "I'd like to know", "Please check",
    "Can I ask", "Would you work out", "I need you to tell me", "Remind me",
)


def _questions(i, s, out, name):
    """Cross the person doing the work with the recipient of its output."""
    intro = _INTRO[i]
    verbs = ("need", "use", "order", "get", "set aside", "count", "bring", "save")
    for j, verb in enumerate(verbs):
        part = (s, "share", "part", "portion")[(i+j) % 4]
        for actor in ("I", "you", "we"):
            # The same grammatical subject can work on any of the four jobs.
            for target, action in (
                (f"my {part}", "ask_user"), (f"your {part}", "ask_assistant"),
                (f"{name}'s {part}", "unclear"),
                ((f"all the {s}", "the entire order", "the whole lot",
                  f"every one of the {s}")[(i+j) % 4], "ask_whole"),
            ):
                yield f"How many {out} will {actor} {verb} for {target}?", action, ()
                yield f"{intro} how many {out} {actor} should {verb} for {target}?", action, ()

        for who, obj, action in (
            ("I", "me", "ask_user"), ("you", "you", "ask_assistant"),
            (name, name, "unclear"),
        ):
            aux = "does" if who == name else "do"
            yield f"How many {out} {aux} {who} {verb}?", action, ()
            yield f"{intro} how many {out} {who} will {verb}?", action, ()
            yield f"{intro} how many {out} to {verb} for {obj}?", action, ()
        for actor in ("I", "you", "we"):
            yield f"How many {out} should {actor} {verb} in total?", "ask_whole", ()
            yield f"{intro} how many {out} {actor} will {verb} altogether?", "ask_whole", ()

    for p, q in _PAIRS:
        action = "ask_"+p.link
        # Let both parties occur before and after the target. Keep the
        # question fixed while varying the non-target's role in the turn.
        for request in (
            f"how many {out} do {p.subject} need",
            f"what's the {out} count for {p.independent}",
            f"how many {out} are there for {p.obj}",
            f"how many {out} go with {p.possessive} {s}",
            f"what does {p.possessive} part take in {out}",
        ):
            for text in (
                f"Forget about {q.independent} for now. {request.capitalize()}?",
                f"I know the answer for {q.possessive} part, but {request}?",
                f"Before we count {q.independent}, {request}?",
                f"{request}? We can do {q.independent} later.",
                f"{request}? I've already counted {q.possessive} {out}.",
            ):
                yield text, action, ()
        for text in (
            f"What about {p.independent} in {out}?",
            f"And how many {out} for {p.obj}?",
            f"{out} for {p.independent}?",
            f"How many {out} for {p.obj}, not {q.obj}?",
            f"How many {out} for {p.possessive} share alone?",
            f"Just {p.possessive} {s}. How many {out} is that?",
            f"For {p.obj} this time, what's the total in {out}?",
            f"How many {out} do {p.possessive} {s} take altogether?",
            f"Count all the {out} for {p.possessive} portion.",
            f"{intro} what {p.possessive} total is in {out}?",
            f"{intro} how many {out} go to {p.obj}?",
            f"{intro} how many {out} are needed by {p.obj}?",
            f"{intro} how many {out} {p.subject}'ll need?",
            f"{intro} the number of {out} for {p.independent}.",
        ):
            yield text, action, ()

    for text in (
        f"How many {out} in all?",
        f"What's that in {out} for the whole batch?",
        f"Forget my part. How many {out} for everything?",
        f"Never mind yours. How many {out} for all the {s}?",
        f"{intro} the grand total in {out}.",
        f"{intro} how many {out} the full order takes?",
    ):
        yield text, "ask_whole", ()
    for text in (
        f"How many {out} for me and you?",
        f"How many {out} do you and I need together?",
        f"{intro} the number of {out} for our two shares combined.",
        f"How many {out} go with the neighbors' {s}?",
        f"How many {out} does {name} need for their share?",
        f"How many {out} for them?",
    ):
        yield text, "unclear", ()


def _clauses(p, n, unit):
    return (
        f"{p.subject} get {n}{unit}",
        f"{p.subject}'ll take {n}{unit}",
        f"{p.subject} can have {n}{unit}",
        f"{p.subject} keep {n}{unit}",
        f"give {p.obj} {n}{unit}",
        f"{n}{unit} go to {p.obj}",
        f"put {p.obj} down for {n}{unit}",
        f"{n}{unit} are for {p.obj}",
        f"{p.possessive} share is {n}{unit}",
        f"{n}{unit} are {p.independent}",
        f"{p.independent} come to {n}{unit}",
    )


def _allocations(i, s, name, a, b, c):
    """Reverse *both* pronouns while holding numbers and syntax constant."""
    for p, q in _PAIRS:
        ab = (p.link, q.link)
        left = _clauses(p, a, " "+s if i % 2 else "")
        right = _clauses(q, b, " "+s if i % 3 == 0 else "")
        for first, second in product(left, right):
            if i % 4 == 0:
                yield f"Of the {a+b} {s}, {first} and {second}.", "allocate", ("ignore",)+ab
            elif i % 4 == 1:
                yield f"{first}. {second[:1].upper()+second[1:]}.", "allocate", ab
            else:
                join = " and " if i % 4 == 2 else ", while "
                yield f"{first}{join}{second}.", "allocate", ab

        for verb in ("save", "keep", "reserve", "set aside", "allow", "count"):
            for text in (
                f"{verb} {a} {s} for {p.obj} and {b} for {q.obj}.",
                f"Can you {verb} {a} for {p.obj} and {b} {s} for {q.obj}?",
                f"{verb} {a} for {p.possessive} part, {b} for {q.possessive} part.",
            ):
                yield text, "allocate", ab
            yield f"Could {q.subject} {verb} {a} {s} for {p.obj}?", "allocate", (p.link,)
            yield f"{verb} {a} {s} for {name}.", "unclear", ("ignore",)
        yield f"{a} {s} each for {p.obj} and {q.obj}.", "unclear", ("ignore",)
        yield f"{p.subject} get {a} or {b} {s}, I forget which.", "unclear", ("ignore",)*2
        yield f"{p.independent} stay at {a}. {q.independent} go from {c} to {b} {s}.", \
            "allocate", (p.link, "ignore", q.link)


def _edits(i, s, out, name, a, b):
    intro = ("Please", "Actually,", "Can you", "Wait,", "Now", "Could you",
             "I need you to", "Sorry,")[i]
    for j, verb in enumerate(("set", "change", "adjust", "update", "reset", "correct")):
        part = ("share", "part", "portion")[(i+j) % 3]
        for target, action, role in (
            (f"my {part}", "allocate", "user"),
            (f"your {part}", "allocate", "assistant"),
            (f"{name}'s {part}", "unclear", "ignore"),
            (f"that {part}", "revise", "focus"),
            ("the total", "pass", "ignore"),
        ):
            yield f"{intro} {verb} {target} to {a} {s}.", action, (role,)
            yield f"{intro} {verb} {target} from {b} to {a}.", action, ("ignore", role)
            yield f"{intro} {verb} {target} to {a} {s} instead of {b}.", action, (role, "ignore")

    for lead in ("No,", "Hang on,", "Sorry,", "I was wrong.", "Actually,", "Wait,"):
        for text, links in (
            (f"make it {a} {s} instead.", ("focus",)),
            (f"I meant {a} {s}.", ("focus",)),
            (f"let's go with {a} for that share.", ("focus",)),
            (f"{a} {s}, not {b}.", ("focus", "ignore")),
            (f"replace {b} with {a} for that part.", ("ignore", "focus")),
        ):
            yield f"{lead} {text}", "revise", links
        for text in (
            f"make it {a} {s} overall.",
            f"I meant {a} {s} in all.",
            f"it's {a} {out} per group.",
            f"we need {a} {out} per {b} {s}.",
        ):
            yield f"{lead} {text}", "pass", ("ignore",)*len(re.findall(r"\d+", text))
        for p, _ in _PAIRS:
            yield f"{lead} make {p.independent} {a} {s}.", "allocate", (p.link,)
            yield f"{lead} I meant {a} for {p.obj}, not {b}.", "allocate", (p.link, "ignore")


def _conversation(s, out, a):
    for p, _ in _PAIRS:
        for unit in (s, out):
            for text in (
                f"I like {p.possessive} {unit}.",
                f"What color are {p.possessive} {unit}?",
                f"Thanks for helping with {p.possessive} {unit}.",
                f"Have you seen {p.possessive} {unit}?",
                f"Can you tell me about {p.possessive} {unit}?",
                f"Why are we talking about {p.possessive} {unit}?",
                f"Where did {p.subject} put the {unit}?",
                f"How do {p.subject} use those {unit}?",
            ):
                yield text, "pass", ()
        yield f"{p.subject} already have {a} spare {out}.", "pass", ("ignore",)


def lessons():
    """Yield only the additional examples, in portion_lessons field order."""
    rng = Random(61027)
    seen = set()
    for i, (s, out, _) in enumerate(_SCENES[:len(_INTRO)]):
        name = _OTHER[i]
        a, b, c = rng.sample(range(3, 90), 3)
        for text, action, links in (
            *_questions(i, s, out, name),
            *_allocations(i, s, name, a, b, c),
            *_edits(i, s, out, name, a, b),
            *_conversation(s, out, a),
        ):
            raw = text[:1].upper()+text[1:]
            if raw in seen:
                continue
            seen.add(raw)
            yield raw, s, out, action, links
