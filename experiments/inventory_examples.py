"""Synthetic token supervision for lists, addressed reports and interruptions.

Each content placeholder carries its object address through clause reordering.
The placeholders disappear before encoding. Chat never imports this generator.
"""

from random import Random

from concepts import LIMIT, tokenize

ORDINALS = ("first", "second", "third", "fourth", "fifth", "sixth")
ROLES = {"amount": "value", "size": "count",
         **{"amount" + word: str(i) for i, word in enumerate(ORDINALS, 1)}}

QUESTIONS = (
    "how many daxs?", "which are daxs?", "do any count as daxs?",
    "which ones qualify?", "can you count the daxs?", "which one qualifies?",
    "how many of them are daxs?", "how many daxs would that make?",
    "which of those count?", "how many would you label as daxs?",
    "which would you pick?", "are any of these daxs?", "what's the total?",
)


def _join(rng, parts):
    sep = rng.choice((", ", ", ", ", ", "; "))
    last = rng.choice((sep, " and ", ", and ", " and "))
    return sep.join(parts[:-1]) + last + parts[-1]


def _group(rng):
    return (rng.choice(("my ", "the ", "my ", "our ", "", ""))
            + rng.choice(("size ", "size ", "")) + "zivs")


def _list(rng, n):
    group = _group(rng)
    units = rng.choice(("each", "each", "end", "end", "end", "head"))
    pieces = ["amount"] * n
    if units == "each":
        pieces = ["amount " + rng.choice(("pebs", "pebs", "peb")) for _ in range(n)]
    elif units == "end":
        pieces[-1] += " pebs"
    numbers = _join(rng, pieces)
    if units == "head":
        frame = rng.choice((
            "i counted the pebs in {g} and got {v}",
            "the peb totals for {g} are {v}",
            "here are the numbers of pebs in {g}: {v}",
            "pebs in {g}, from left to right: {v}",
            "i checked {g} for pebs and found {v}",
            "for {g}, my peb counts are {v}",
            "i made a list of how many pebs were inside {g}: {v}",
        ))
    else:
        frame = rng.choice((
            "{g} have {v}", "{g} hold {v}", "{g} contain {v}",
            "{g} now hold {v}", "{g} contain {v} respectively",
            "{g} have {v} in them", "{g} are filled with {v}",
            "{g} on the bench hold {v}", "{g} are lined up with {v} inside",
            "i have {g} holding {v}", "there are {g} here with {v}",
            "we have {g} containing {v}", "i've got {g} with {v} in them",
            "i lined up {g}. they have {v}", "here's what i found in {g}: {v}",
            "in {g} i counted {v}", "looking inside {g}, i see {v}",
            "checking {g} in order, i get {v}", "inside {g} there are {v}",
            "i loaded {g} with {v}", "i put {v} in {g}",
            "i found {v} inside {g}", "there are {v} in {g} now",
            "i counted {v} in {g}", "i've got {v} in {g}, respectively",
            "i split the supply into {v} between {g}",
            "i dealt {v} into {g}", "we've put {v} into {g} in that order",
            "from left to right there are {v} in {g}", "{v} are sitting in {g}",
            "i ended up with {v} in {g}", "{v} in {g}, in order",
        ))
    return frame.format(g=group, v=numbers)


def _indexed(rng, n):
    order = list(range(n))
    if rng.random() < .85:
        rng.shuffle(order)
    group = _group(rng)
    style = rng.choice(("before", "before", "after", "after", "mixed", "short"))
    if n >= 5 and rng.random() < .65:
        style = "short"
    embedded = rng.random() < .22
    frames = {
        "before": ("{o} holds {v}", "{o} contains {v}", "{o} has {v}",
                   "in {o} i see {v}", "in {o} there are {v}", "{o} got {v}",
                   "i gave {o} {v}", "i put in {o} a total of {v}"),
        "after": ("{v} in {o}", "{v} inside {o}", "i put {v} into {o}",
                  "i counted {v} in {o}", "there are {v} in {o}", "{v} went into {o}"),
        "short": ("{o}: {v}", "{o} has {v}", "{v} in {o}"),
    }
    common = rng.choice(frames["before" if style == "mixed" else style])
    repeat_unit = rng.random() < .4
    prefix_unit = not embedded and rng.random() < .18
    parts = []
    for j, i in enumerate(order):
        word = ORDINALS[i]
        ref = word
        if i == n-1 and rng.random() < .12:
            ref = "last"
        elif i == j == 1 and order[0] == 0 and rng.random() < .12:
            ref = "next"
        obj = "the " + ref
        if not j and embedded:
            obj += " of " + group
        elif rng.random() < .22:
            obj += " one"
        value = "amount" + word
        if not prefix_unit and (not j or repeat_unit):
            value += rng.choice((" pebs", " pebs", " pebs", " peb"))
        if style == "mixed":
            frame = rng.choice(frames[rng.choice(("before", "after"))])
        elif style == "short" or rng.random() < .62:
            frame = common
        else:
            frame = rng.choice(frames[style])
        if j and style == "before" and rng.random() < .25:
            frame = "{o} {v}"
        if value.endswith(" peb"):
            frame = frame.replace("there are", "there is")
        parts.append(frame.format(o=obj, v=value))
    body = _join(rng, parts)
    if embedded:
        return body
    if prefix_unit:
        return rng.choice(("pebs in ", "peb counts for ", "i checked the pebs in ")) + group + ": " + body
    return rng.choice(("{g}: ", "for {g}, ", "i have {g}. ", "i checked {g}: ",
                       "in {g}, ", "here's what i put in {g}. ")).format(g=group) + body


def _negative(rng, n):
    group = _group(rng)
    numbers = _join(rng, ["7"] * n)
    kind = rng.randrange(4)
    if kind < 2:
        report = (_list if kind == 0 else _indexed)(rng, n)
        return rng.choice((
            "imagine {}", "suppose {}", "what if {}?", "is it true that {}?",
            "did i ever say {}?", "i didn't say {}", "she said that {}",
            'he wrote "{}"', 'i read "{}" in a book', "maybe {}", "what if someone said {}?",
            "i don't believe {}", "it's false that {}", "i used to think {}",
            "it's a mistake to assume {}", "it isn't true that {}", "i'm not sure whether {}",
        )).format(report)
    if kind == 2:
        return rng.choice((
            "the prices for {g} are {v}", "my receipt lists {v} for {g}",
            "was that {v} pebs in {g}?", "could {g} hold {v} pebs?",
            "do {g} have {v} pebs inside?", "should i put {v} pebs into {g}?",
            "can you check whether {g} contain {v} pebs?", "are there {v} pebs in {g}?",
            "how many pebs would fit in {g} if i bought {v} more?",
            "i never put {v} pebs in {g}", "there aren't {v} pebs inside {g}",
            "these are the numbers on {g}: {v}", "i paid {v} for {g}",
            "the scores for {g} are {v}", "my friends guessed {v} pebs for {g}",
            "the order numbers on my receipt for {g} are {v}",
            "which of {g} weigh {v} grams?", "if {g} held {v} pebs, how many daxs?",
        )).format(g=group, v=numbers)
    return rng.choice((
        "i sold 7 of {g} to buy 7 pebs", "i need 7 more pebs for {g} by 7",
        "i bought {g} for 7 each on may 7", "would 7 pebs be enough to fill {g}?",
        "i found 7 pebs under {g} and 7 behind them", "i lost 7 pebs and 7 of {g}",
        "the first of {g} took 7 minutes and the second took 7 minutes",
        "is a third of 7 pebs enough for {g}?", "a fourth of {g} hold 7 pebs",
        "i filled a third of {g} with 7 pebs", "i gave a fourth of my 7 pebs to each of {g}",
        "a third of {g} have 7 pebs and the rest have 7",
        "there is a fourth of a peb in each of {g}",
        "7 pebs fill a third of {g} and 7 pebs fill the rest",
        "did you see the 7 pebs on top of {g}?", "i used to have 7 pebs in each of {g}",
        "they said the first of {g} had 7 pebs and the second had 7",
    )).format(g=group)


def examples():
    """Return 8,192 unique turns per action, with a label for each token."""
    rng = Random(3290)
    rows = {}
    for action, render in (("list", _list), ("indexed", _indexed), ("pass", _negative)):
        target = len(rows) + 8192
        for _ in range(100000):
            n = rng.choice((2, 3, 3, 3, 4, 4, 4, 5, 6))
            text = render(rng, n)
            if rng.random() < .25:
                text = rng.choice(("today ", "okay, ", "so ", "just now ", "well, ", "by the way, ",
                                   "in our game, ", "as of now, ", "here ", "this time, ")) + text
            if not text.endswith("?"):
                if action != "pass" and rng.random() < .4:
                    text += rng.choice((". ", ", ")) + rng.choice(QUESTIONS)
                else:
                    text += rng.choice((".", ".", "", "."))
            raw = tokenize(text)
            if len(raw) > LIMIT:
                continue
            labels = tuple(ROLES.get(t, "none") for t in raw) if action != "pass" else ("none",) * len(raw)
            tokens = tuple(str(n) if t == "size" else
                           ("1" if raw[i+1:i+2] == ("peb",) else "7") if t in ROLES else t
                           for i, t in enumerate(raw))
            # Keep a single example per form after both digits and pronoun
            # candidates have lost their identities in the number encoder.
            key = tuple("#" if t.isdecimal() or t == "one" else t for t in tokens)
            if rows.setdefault(key, (tokens, action, labels))[1:] != (action, labels):
                raise ValueError(f"Ambiguous inventory training example {tokens}")
            if len(rows) == target:
                break
        else:
            raise ValueError(f"Insufficient unique {action} examples")
    result = list(rows.values())
    rng.shuffle(result)
    return result
