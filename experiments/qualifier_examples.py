"""ADR 0071. Synthetic training pairs that move a qualification between two facts."""

from collections import Counter
from random import Random

from owned import request

KINDS = ("skip", "direct", "deny", "uncertain", "assume", "report", "contents")
PEOPLE = ("Tessa", "Nita", "Asha", "Zeke", "Nell", "Hana", "Vera", "Juno",
          "Paige", "Otto", "Emil", "Lars", "Quinn", "Petra", "Kira", "Teo")
UNITS = ("beads", "screws", "cards", "pins", "buttons", "bottles", "pens", "spools",
         "nuts", "stones", "rolls", "balls", "apples", "oranges", "coins", "bolts",
         "pencils", "cups", "shells", "books", "beans", "candles", "tiles", "jars")


def background(rng):
    subject, states = rng.choice((
        ("the side gate", ("locked", "open", "painted green")),
        ("the shop", ("open today", "closed for lunch", "busy")),
        ("the weather", ("fine", "cold", "getting warmer")),
        ("the kitchen", ("clean", "warm", "ready for use")),
        ("the next bus", ("late", "already here", "due soon")),
        ("the meeting", ("over", "on Friday", "at the library")),
        ("the light in the hall", ("on", "off", "broken")),
        ("the delivery", ("on its way", "early", "due tomorrow")),
        ("the floor", ("wet", "dry", "made of wood")),
        ("the water", ("clear", "hot", "running again")),
        ("the train", ("on time", "full", "at the station")),
        ("the garden", ("in bloom", "quiet", "in the shade")),
    ))
    return f"{subject} is {rng.choice(states)}"


def frames(speaker):
    """Use the very same frame on the background or the measurement."""
    return (
        ("deny", ("it is false that {}", "I deny that {}", "it isn't true that {}",
                  "it is wrong to say that {}", "I disagree that {}", "it's not the case that {}",
                  "I reject the claim that {}", "the claim that {} is false",
                  "the statement that {} is incorrect", "{}, but that statement is false")),
        ("uncertain", ("maybe {}", "I am unsure whether {}", "it might be that {}",
                       "I suspect {}", "it is possible that {}", "I wonder if {}", "perhaps {}",
                       "I'm not certain that {}", "whether {} is unclear", "{}, but I'm not sure",
                       "{}, or so I think", "I'm unsure if {}")),
        ("assume", ("suppose {}", "imagine that {}", "assume for now that {}",
                    "for the sake of argument, suppose {}", "let's pretend {}",
                    "hypothetically, {}", "if {}, the plan will change",
                    "if {}, we can continue", "{}, just as a working assumption",
                    "imagine for this example that {}")),
        ("report", (f"{speaker} says {{}}", f"{speaker} said that {{}}",
                    f"{speaker} told me {{}}", f"{speaker} reports that {{}}",
                    f"{speaker} insists that {{}}", f"{speaker} claims {{}}",
                    f"according to {speaker}, {{}}", f"I heard from {speaker} that {{}}",
                    f"{{}}, according to {speaker}", f"{{}}, {speaker} says",
                    f"{{}}, or so {speaker} tells me", f"{{}}, {speaker} reported")),
    )


def group(rng, measurement_first):
    pick = rng.choice
    owner, speaker = rng.sample(PEOPLE, 2)
    name = "".join(pick("bcdfghjklmnprtvwz")+pick("aeiou") for _ in range(rng.randint(3, 4)))
    number, unit = str(rng.randint(3, 48)), pick(UNITS)
    amount = f"{number} {unit}"
    obj = pick((f"{owner}'s {name}", f"the {name} belonging to {owner}",
                f"the {name} of {owner}", f"the {name} owned by {owner}",
                f"the {name} that {owner} owns", f"the {name} {owner} owns"))
    size = pick(("capacity", "limit", "maximum capacity", "full capacity"))
    fact = pick((f"the {size} of {obj} is {amount}", f"the {size} for {obj} is exactly {amount}",
                 f"{obj} has a {size} of {amount}", f"{obj} holds up to {amount}",
                 f"{obj} holds exactly {amount} when full", f"{obj} can take at most {amount}",
                 f"{amount} is the {size} of {obj}", f"it takes {amount} to fill {obj}",
                 f"the most that will fit in {obj} is {amount}", f"{obj} tops out at {amount}",
                 f"{obj} can hold {amount} and no more", f"{obj} is full at {amount}",
                 f"exactly {amount} fit in {obj} at full capacity",
                 f"{amount} is the maximum for {obj}", f"{obj} is designed to hold exactly {amount}"))
    detail = background(rng)
    modifiers = frames(speaker)

    def row(kind, claim, other, first=measurement_first):
        parts = (claim, other) if first else (other, claim)
        text = " ".join(s[0].upper()+s[1:]+"." for s in parts)
        turn = request(text)
        if not turn or len(turn.quantities) != 1:
            raise AssertionError(f"Invalid synthetic measurement: {text}")
        if kind == "skip":
            return turn, KINDS.index(kind), (-1,)*5
        words = (name, unit, number, owner.casefold())
        if kind == "report":
            words += (speaker.casefold(),)
        tokens = turn.tokens
        if len(set(words)) != len(words) or any(tokens.count(w) != 1 for w in words):
            raise AssertionError(f"Ambiguous synthetic roles: {text}")
        positions = tuple(tokens.index(w) for w in words)
        boundary = tokens.index(".")
        if (turn.quantities != ((positions[2], int(number)),) or positions[1] != positions[2]+1
                or any((i < boundary) != first for i in positions)):
            raise AssertionError(f"Role outside its measurement: {text}")
        return turn, KINDS.index(kind), positions+(-1,)*(5-len(positions))

    for kind, choices in modifiers:
        frame = pick(choices)
        direct = row("direct", fact, frame.format(detail))
        qualified = row(kind, frame.format(fact), detail)
        if Counter(direct[0].tokens) != Counter(qualified[0].tokens):
            raise AssertionError("Qualification changed the bag of tokens")
        yield direct
        yield qualified

    # Count only the current contents, with and without a qualified background.
    observations = (f"{obj} contains {amount} now", f"{obj} has {amount} inside",
                    f"{obj} is carrying {amount} today", f"right now {obj} holds {amount}",
                    f"there are {amount} in {obj}", f"the current count in {obj} is {amount}",
                    f"I counted {amount} inside {obj}", f"{amount} are sitting in {obj}")
    a, b = rng.sample(observations, 2)
    yield row("contents", a, detail)
    _, choices = pick(modifiers)
    yield row("contents", b, pick(choices).format(detail), not measurement_first)

    # Corrections and instructions belong to other readers, even with one number.
    correction = pick(("correction: {}", "I was mistaken earlier, {}",
                       "let me correct that, {}", "I need to correct myself, {}"))
    command = pick((f"put {amount} inside {obj}", f"remove {amount} from {obj}",
                    f"check whether {obj} can hold {amount}", f"please count {amount} into {obj}",
                    f"find out if {amount} will fit in {obj}"))
    yield row("skip", correction.format(fact), detail)
    yield row("skip", command, detail, not measurement_first)


def examples(n=4800):
    """Twelve rows per group. Alternate which sentence contains the measurement."""
    rng = Random(71001)
    for i in range(n):
        yield from group(rng, i % 2 == 0)
