"""Synthetic training stories. The writer knows the operands before rendering prose."""

import random
from string import Formatter


# A units of supply for B units of work.
_RATES = (
    ("cups of flour", "loaves", "bake"),
    ("dollars", "tickets", "buy"),
    ("sheets of paper", "booklets", "print"),
    ("hours", "orders", "fill"),
    ("screws", "shelves", "install"),
    ("balls of yarn", "scarves", "knit"),
    ("liters of paint", "rooms", "paint"),
    ("buttons", "shirts", "sew"),
    ("batteries", "radios", "power"),
    ("slices of bread", "sandwiches", "make"),
    ("bags of soil", "pots", "fill"),
    ("minutes", "parcels", "wrap"),
    ("tokens", "games", "play"),
    ("bags of mortar", "walls", "build"),
    ("meters of wire", "lamps", "connect"),
)

_RATE_FACTS = (
    "I need {a} {supply} for every {b} {work}.",
    "It takes {a} {supply} to {verb} {b} {work}.",
    "To {verb} {b} {work}, we use {a} {supply}.",
    "For {b} {work} I usually need {a} {supply}.",
    "We budget {a} {supply} per {b} {work}.",
    "{b} {work} require {a} {supply}.",
    "The ratio is {a} {supply} to {b} {work}.",
    "With {a} {supply} I can {verb} exactly {b} {work}.",
    "Each batch of {b} {work} uses {a} {supply}.",
)

# A carries the unit being requested. B counts groups.
_PRODUCTS = (
    "I have {b} {box}s of {item}.|Each holds {a} {item}.|How many {item} do I have?",
    "There are {a} {item} in a {box}.|How many {item} are in {b} such {box}s?",
    "We packed {a} {item} into each of {b} {box}s.|How many did we pack in all?",
    "{name} has {b} {box}s with {a} {item} each.|How many {item} is that?",
    "If I buy {b} {box}s of {a} {item}, how many {item} will I get?",
    "A {box} of {item} costs {a} dollars.|What is the price of {b} {box}s?",
    "I bought {b} {item} at {a} dollars apiece.|How much did I spend?",
    "At {a} dollars per {box}, how much would {b} {box}s cost?",
    "We can {verb} {a} {work} per day.|How many can we {verb} in {b} days?",
    "For {b} weeks we sold {a} {item} a week.|How many did we sell altogether?",
    "{name} makes {a} {item} an hour.|How many will {name} make in {b} hours?",
    "I want to {verb} {b} {work}.|Each takes {a} {supply}.|How many {supply} will I need?",
    "We use {a} {supply} for each job.|How many {supply} do {b} jobs take?",
    "Each of the {b} teams gets {a} {item}.|Find the total number of {item} handed out.",
    "How many {item} are needed if {b} people get {a} {item} each?",
    "There are {b} rows of {a} seats in the hall.|How many seats are there?",
)

_OTHER = (
    "I have {a} {item}.|{name} gives me {b} more.|How many do I have now?",
    "A {box} holds {a} red and {b} blue {item}.|How many {item} in all?",
    "We packed {a} {item} today and {b} yesterday.|How many did we pack altogether?",
    "I sold {b} of my {a} {item}.|How many do I have left?",
    "{name} has {a} {item} and I have {b}.|How many more does {name} have?",
    "I have {a} {item} in {b} {box}s.|How many {item} are in the last {box}?",
    "I bought {a} {box}s of {item} for {b} dollars in total.|How many {item} did I buy?",
    "I own {a} {item} and {b} empty {box}s.|How much did the {item} cost?",
    "Our shop has {a} {box}s.|{name} is {b} years old.|Where is the shop?",
    "We can {verb} {a} {work} per hour.|We started at {b} minutes past noon.|When did we stop?",
    "We need {a} {supply} for {b} {work}.|{name} has {n} {item}.|How old is {name}?",
    "Each {box} holds {a} {item}.|I own {b} {box}s and give away {n}.|How many {box}s remain?",
)

_EXTRAS = (
    "The shop has {d} windows.",
    "There are {d} trees outside.",
    "My street is {d} miles long.",
    "The clock is {d} minutes fast.",
    "I have {d} cousins.",
    "The delivery took {d} days.",
    "A nearby school has {d} classrooms.",
    "The building is {d} years old.",
)


def _ratio(rng, divisor):
    fact = rng.choice(_RATE_FACTS)
    if divisor == "b":
        total = rng.choice(("I plan to {verb} {n} {work}.", "We have an order for {n} {work}."))
        ask = "How many {supply} will I need?"
        direct = rng.choice(("How many {supply} does it take to {verb} {n} {work}?",
                             "How many {supply} for {n} {work}?"))
    else:
        total = rng.choice(("I have {n} {supply}.", "We only have {n} {supply} available."))
        ask = "How many {work} can I {verb}?"
        direct = rng.choice(("With {n} {supply}, how many {work} could we {verb}?",
                             "How many {work} can I {verb} with {n} {supply}?"))
    return rng.choice(([fact, direct], [total, fact, ask], [fact, total, ask]))


def _story(rng, kind):
    supply, work, verb = rng.choice(_RATES)
    words = dict(supply=supply, work=work, verb=verb,
                 item=rng.choice("pencils marbles stickers pins beads cards ribbons badges".split()),
                 box=rng.choice("bag tray pack basket tin carton crate".split()),
                 name=rng.choice("Mira Lee Akira Alex Robin Sam Jo".split()))
    a, b, n = rng.sample(range(2, 33), 3)
    if 12 not in (a, b, n) and rng.random() < .18:
        a, b = rng.sample((a, 12), 2)
    divisor = None
    if kind == "other":
        a, b, n = sorted((a, b, n), reverse=True)  # Positive differences.
        parts = rng.choice(_OTHER).split("|")
    elif kind == "ratio":
        if supply in ("batteries", "buttons", "screws", "slices of bread", "sheets of paper"):
            a, b = max(a, b), min(a, b)
        divisor = rng.choice(("a", "b"))
        parts = _ratio(rng, divisor)
        # Use whole batches, keeping all mentions distinct.
        base = a if divisor == "a" else b
        n = rng.choice([base * i for i in range(2, 13) if base * i not in (a, b)])
    else:
        parts = rng.choice(_PRODUCTS).split("|")
    values = dict(a=a, b=b, n=n)
    extras = int(rng.random() < .45)
    if extras and not any("{n}" in p for p in parts):
        extras += int(rng.random() < .18)
    for key, extra in zip("uv", rng.sample(_EXTRAS, extras)):
        parts.insert(rng.randrange(len(parts)), extra.replace("{d}", "{" + key + "}"))
        values[key] = rng.choice([i for i in range(2, 51) if i not in values.values()])

    # Read only the author's slots, never the English or the substituted numbers.
    template = " ".join(parts)
    slots = [key for _, key, _, _ in Formatter().parse(template) if key in values]
    program = ("pass",)
    target = -1
    if kind != "other":
        i, j = [i for i, key in enumerate(slots) if key in ("a", "b", "n") and key != divisor]
        program = ("new", i, j, slots.index(divisor) if divisor else -1)
        target = slots.index("b" if divisor == "a" else "a")
    for key in slots:
        if values[key] == 12 and rng.random() < .8:
            values[key] = "a dozen"
    text = template.format(**words, **values)
    return text[0].upper() + text[1:], program, target


def labeled(seed=31, count=4500):
    """Return (prompt, program, index of factor carrying the requested unit)."""
    rng = random.Random(seed)
    rows = {}
    for i in range(count):
        kind = ("product", "ratio", "other", "ratio", "product")[i % 5]
        while True:
            text, program, target = _story(rng, kind)
            if text not in rows:
                rows[text] = (program, target)
                break
    result = [(text, program, target) for text, (program, target) in rows.items()]
    rng.shuffle(result)
    return result


def examples(seed=31, count=4500):
    """Generate distinct training prompts and zero-based operand addresses."""
    return [(text, program) for text, program, _ in labeled(seed, count)]
