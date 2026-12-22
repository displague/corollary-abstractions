"""Capacity assertions and contrasts. Only training code knows the constructions."""

from random import Random

from concept_examples import examples as earlier
from concepts import tokenize


def examples():
    rng = Random(5310)
    pick = rng.choice
    result = {}

    def add(t, define=False):
        if len(t) > 40:
            return
        roles = {"ziv": "name", "pebs": "unit", "7": "capacity"} if define else {}
        row = ("define" if define else "pass", tuple(roles.get(w, "none") for w in t))
        if result.setdefault(t, row) != row:
            raise ValueError("Conflicting supervision")

    for t, act, *_ in earlier():
        if "7" in t:
            add(t, act == "define")

    for _ in range(11500):
        lead = pick(("", "", "", "by the way, ", "in our game ", "for this puzzle, ",
                     "around here ", "in the shop, ", "just so you know, ", "well, ",
                     "remember, ", "a quick definition: ", "let me explain. "))
        container = pick("case carton holder basket tube packet drawer bin pouch crate "
                         "sack jug tin box tray bag container sleeve barrel rack".split())
        size = pick(("", "", "little ", "small ", "special ", "wooden ", "round "))
        noun = size + container
        article = pick(("one", "a", "each", "every"))
        subject = article + " ziv"
        volume = pick(("", "", "up to ", "a total of ", "a maximum of ", "no more than ",
                       "at most ", "as many as ", "exactly ")) + "7 pebs"
        verb = pick(("hold", "fit", "carry", "take", "store", "accommodate"))
        holds = pick((verb + "s", "can " + verb, "has room for", "has space for",
                      "has a capacity of", "is designed to hold", "takes", "fits"))
        desc = pick((f"that {holds}", f"which {holds}", "with space for", "with room for",
                     "with a capacity of", "able to hold", "that will fit"))
        obj = f"a {noun} {desc} {volume}"
        intro = pick(("we call", "i call", "let's call", "we'll call", "let me call"))
        suffix = pick(("", "", " at most", " when full", " and no more", " in all", " max"))
        fact = pick((
            f"{subject} {holds} {volume}{suffix}",
            f"{subject} is {obj}", f"ziv means {obj}", f"we use ziv to mean {obj}",
            f"{intro} {obj} a ziv", f"{obj} is called a ziv",
            f"{obj} is what we call a ziv", f"a ziv is our name for {obj}",
            f"i use the term ziv for {obj}", f"the word ziv describes {obj}",
            f"by a ziv i mean {obj}", f"we use the name ziv for {obj}",
            f"the capacity of a ziv is {volume}", f"a ziv has a limit of {volume}",
            f"a ziv is full at {volume}", f"a ziv tops out at {volume}",
            f"{subject} can {verb} {volume}{suffix}",
            f"{volume} is as much as {subject} can {verb}",
            f"{volume} will fit into {subject}{suffix}",
            f"{volume} is the limit for {subject}",
            f"{volume} are all that fit inside {subject}",
            f"there is room for {volume} inside {subject}",
            f"there's space for {volume} in {subject}",
            f"{subject} is made to {verb} {volume}",
            f"{pick(('we', 'i', 'you'))} can {verb} {volume} in {subject}{suffix}",
            f"{intro} this {noun} a ziv. it {holds} {volume}",
            f"i have a {noun} called a ziv. it {holds} {volume}",
            f"our {noun} is called a ziv and {holds} {volume}",
            f"a ziv is a {noun}. {volume} fit inside it",
            f"the most a ziv can {verb} is {volume}",
        ))
        add(tokenize(lead + fact + pick(("", ".", ".", "!"))), True)
        # Questions, scope changes, actual occupancy, rates and unrelated senses.
        event = pick(("contained", "had", "was holding", "now has", "currently contains",
                      "is carrying", "is filled with", "happens to hold", "has just"))
        other = pick((
            f"if {fact}, how many would i need", f"suppose {fact}",
            f"pretend {fact}", f"imagine {fact}", f"let's pretend {fact}",
            f"she told me {fact}", f"someone said '{fact}'", f'i read "{fact}"',
            f"i wish {fact}", f"i doubt {fact}", f"what if {fact}", f"is it true that {fact}",
            f"did you say {fact}", f"i don't believe {fact}", f"i never said {fact}",
            f"i wonder whether {fact}", f"does {subject} {verb} {volume}",
            f"{subject} doesn't {verb} {volume}", f"{subject} isn't {obj}",
            f"{subject} is not {obj}", f"{subject} is a {noun} without {volume}",
            f"the ziv in the {noun} {event} {volume}", f"{subject} {event} {volume}",
            f"i found {volume} in a ziv", f"i put {volume} in {subject} today",
            f"my ziv contains {volume}", f"each of my zivs {event} {volume}",
            f"a ziv is a game with {volume}", f"a ziv is a tool for making {volume}",
            f"a ziv is a {noun} that costs {volume}", f"{subject} produces {volume} a day",
            f"{subject} has {volume} left", f"we need {volume} for {subject}",
            f"i have {volume} and a ziv", f"{subject} takes {volume} to build",
        ))
        add(tokenize(lead + other + pick(("", ".", ".", "?"))))
    return [(t, *row) for t, row in result.items()]
