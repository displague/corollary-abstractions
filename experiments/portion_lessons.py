"""Offline supervision for sharing a quantity in an active proportional task.

The active problem supplies plural input and output units. Each example
labels one new message. In revisions an earlier turn established whose
share is in focus. A named owner overrides that focus. Digits are linked
in surface order, including background counts and superseded figures.

Predict 3,900 to 4,300 distinct messages, balanced owner questions and
owner mentions, with at least 300 reversals involving two owners. These
are training materials only. No generation machinery belongs in Chat.
"""
from collections import namedtuple
from random import Random
import re


# Input units, proportional output units, and an activity with the input.
_SCENES = (
    ("bracelets", "beads", "string"),
    ("jackets", "buttons", "sew"),
    ("canoes", "paddles", "launch"),
    ("shelves", "brackets", "mount"),
    ("banners", "eyelets", "hem"),
    ("booklets", "sheets", "print"),
    ("tents", "stakes", "pitch"),
    ("crates", "labels", "ship"),
    ("lanterns", "batteries", "test"),
    ("rackets", "strings", "restring"),
    ("tables", "legs", "assemble"),
    ("murals", "tiles", "lay"),
    ("rafts", "logs", "lash together"),
    ("kites", "rods", "frame"),
    ("wagons", "wheels", "restore"),
    ("wheels", "spokes", "true"),
    ("sets", "repetitions", "complete"),
    ("albums", "sleeves", "sort"),
    ("robots", "gears", "build"),
    ("baskets", "reeds", "weave"),
    ("medals", "ribbons", "present"),
    ("jerseys", "patches", "embroider"),
    ("planes", "seats", "refit"),
    ("tournaments", "matches", "host"),
    ("benches", "planks", "sand"),
    ("lamps", "bulbs", "install"),
    ("boards", "screws", "fasten"),
    ("pallets", "crates", "unload"),
    ("heats", "laps", "swim"),
    ("tours", "stops", "lead"),
)

_Person = namedtuple("_Person", "link subject obj possessive independent reflexive")
_USER = _Person("user", "I", "me", "my", "mine", "myself")
_PARTNER = _Person("assistant", "you", "you", "your", "yours", "yourself")
_OTHER = ("Jules", "Kay", "Luz", "Drew", "Lin", "Mika", "Sasha", "Trent")
_SKIP = "ignore"
_FOCUS = "focus"


def _shared(s, out, verb, a, b, c, total):
    """Reverse both owners while holding the quantities and task fixed."""
    for p, q in ((_USER, _PARTNER), (_PARTNER, _USER)):
        for text in (
            f"{p.subject}'ll take {a} {s}.",
            f"{p.subject} get {b} of the {s}.",
            f"{c} {s} for {p.obj}, please.",
            f"Reserve {a} for {p.obj}.",
            f"{p.possessive} share is {b} {s}.",
            f"Put {c} {s} under {p.possessive} name.",
            f"{a} of those {s} are {p.independent}.",
            f"{b} {s} have been assigned to {p.obj}.",
            f"{q.subject} can set aside {c} {s} for {p.obj}.",
            f"Let's say {p.subject} keep {a} of them.",
            f"What if {p.subject} handled {b} of the {s}?",
            f"Suppose {p.subject} want {c} {s}.",
            f"{q.subject} want {p.obj} to {verb} {a} of the {s}.",
            f"{p.subject}'ll put {b} of the {s} aside for {p.reflexive}.",
            f"Could {q.subject} save {c} {s} for {p.obj}?",
        ):
            yield text, "allocate", (p.link,)
        for text in (
            f"Out of {total} {s}, {p.subject}'d like {a}.",
            f"Of the {total} {s} on the list, allot {b} to {p.obj}.",
            f"Change {p.possessive} share from {a} to {c} {s}.",
            f"Earlier {p.subject} had {b} {s}. Now {p.subject} get {a} instead.",
        ):
            yield text, "allocate", (_SKIP, p.link)
        yield f"Make it {c} {s} for {p.obj} rather than {b}.", "allocate", (p.link, _SKIP)
        yield f"{p.independent} should be {a} of the {total} {s}.", "allocate", (p.link, _SKIP)
        for text in (
            f"{p.subject}'ll take {a} {s} and {q.subject} can have {b}.",
            f"{c} for {p.obj}, {a} for {q.obj}.",
            f"Assign {b} {s} to {p.obj} and {c} to {q.obj}.",
            f"{a} of the {s} are {p.independent}. The other {b} are {q.independent}.",
            f"{p.possessive} part is {c} {s}, while {q.possessive} part is {a}.",
            f"How about {p.subject} {verb} {b} of the {s} and {q.subject} do {c}?",
        ):
            yield text, "allocate", (p.link, q.link)
        yield (f"We have {total} {s}. Of those, {p.subject} get {a} and {q.subject} get {c}.",
               "allocate", (_SKIP, p.link, q.link))
        yield (f"Leave {p.independent} at {a} {s} but change {q.independent} from {b} to {c}.",
               "allocate", (p.link, _SKIP, q.link))

        for text in (
            f"How many {out} for {p.obj}?",
            f"For {p.possessive} {s}, how many {out} are needed?",
            f"Work out the {out} for {p.possessive} part.",
            f"What does {p.possessive} share come to in {out}?",
            f"How many {out} would {p.subject} need?",
            f"{p.independent} would take how many {out}?",
            f"Can {q.subject} figure out how many {out} {p.subject} need?",
            f"Tell me how many {out} go with {p.possessive} {s}.",
            f"If {q.subject} help with {p.possessive} {s}, how many {out} will that take?",
            f"Just for {p.independent}, what would the {out} count be?",
            f"I'm wondering how many {out} {p.subject} should plan for.",
        ):
            yield text, "ask_"+p.link, ()

        for text in (
            f"Don't reserve {a} {s} for {p.obj}.",
            f"{p.subject} never asked for {b} {s}.",
            f"Those {c} {s} aren't {p.independent}.",
            f"I'm not sure whether {a} or {b} {s} are meant for {p.obj}.",
        ):
            yield text, "unclear", (_SKIP,)*len(re.findall(r"[0-9]+", text))


def _context(s, out, a, b, c, third, other, unit):
    """Include whole-quantity changes with the same units as share changes."""
    for text in (
        f"How many {out} do we need altogether?",
        f"How many {out} go into the entire order of {s}?",
        f"What's the total number of {out}?",
        f"Count the {out} for all the {s}, please.",
        f"I need the full count of {out} for the whole order.",
        f"Can you tell me how many {out} that is in all?",
        f"What does the original number of {s} come to in {out}?",
        f"How many {out} would it take to cover every one of the {s}?",
    ):
        yield text, "ask_whole", ()

    for text in (
        f"Actually, make that {a} {s}.",
        f"Set that share to {b} instead.",
        f"Wait, that should be {c} {s}.",
        f"I meant {a} for that part.",
        f"Round that portion to {b} {s}.",
        f"On second thought, change that allotment to {c}.",
    ):
        yield text, "revise", (_FOCUS,)
    yield f"Change that share from {a} to {b} {s}.", "revise", (_SKIP, _FOCUS)
    yield f"I said {c} earlier. Make that {a} {s} instead.", "revise", (_SKIP, _FOCUS)
    yield f"Use {b} rather than {a} for that part.", "revise", (_FOCUS, _SKIP)
    yield f"Sorry, {c} {s} instead of {b} for that share.", "revise", (_FOCUS, _SKIP)

    for text in (
        f"Actually, make that {a} {s} in total.",
        f"We need {b} {s} altogether.",
        f"Set the whole order to {a} {s}.",
        f"I'll take {a} {s} as the new total.",
        f"Suppose we want {c} {s} in all.",
        f"Can you change the original amount to {b} {s}?",
        f"Instead of {a} {s} in all, make it {c}.",
        f"Change the total from {a} to {b} {s}.",
        f"Wait, that should be {c} {out} per group.",
        f"Use {b} {out} for each group of {a} {s}.",
        f"Change the group size to {a} {s}.",
        f"The rate was {b} {out} for every {c} {s}.",
        f"Actually it's per {a} {s}, not per {b}.",
        f"I meant {b} {out} per {a} {s}.",
        f"I have {c} {out} left over.",
        f"If {a} {other} use {b} {unit}, how many {unit} for {c} {other}?",
        f"Lets switch topics. I bought {a} {other} and sold {b}. How many are left?",
        f"Can you multiply {a} by {b}?",
        f"Is {c} an even number?",
        f"How do you pronounce the word {s}?",
        f"Do you like {s}?",
        f"What are {out} made of?",
        f"Tell me something about {s}.",
        f"Why are we counting {out}?",
    ):
        yield text, "pass", (_SKIP,)*len(re.findall(r"[0-9]+", text))

    for text in (
        f"Set aside {a} {s} for {third}.",
        f"{third} will take {b} of the {s}.",
        f"I promised {c} {s} to {third}.",
        f"How many {out} would {third} need?",
        f"Of the {s}, {a} are for the neighbors.",
        f"Don't give either of us {b} {s}.",
        f"Should {c} of the {s} go to me or to you?",
        f"For both our shares combined, how many {out}?",
        f"What do we get in {out} if we put mine and yours together?",
    ):
        yield text, "unclear", (_SKIP,)*len(re.findall(r"[0-9]+", text))


def lessons():
    """Yield (message, active input unit, output unit, action, digit links)."""
    rng = Random(92417)
    counts = rng.sample(range(2, 2+len(_SCENES)), len(_SCENES))
    seen = set()
    for i, (s, out, verb) in enumerate(_SCENES):
        a, b, c = (counts[(i+j) % len(counts)] for j in (0, 7, 15))
        total = a+b+c+rng.randrange(9)
        other, unit, _ = _SCENES[(i+11) % len(counts)]
        samples = [
            *_shared(s, out, verb, a, b, c, total),
            *_context(s, out, a, b, c, _OTHER[i % len(_OTHER)], other, unit),
        ]
        for text, action, links in samples:
            raw = text[:1].upper()+text[1:]
            if raw in seen or len(re.findall(r"[0-9]+", raw)) != len(links):
                raise ValueError(f"Duplicate message or misaligned quantities in {raw!r}")
            seen.add(raw)
            yield raw, s, out, action, links
