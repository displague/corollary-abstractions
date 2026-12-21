"""Synthetic supervision for a conversation reader. No inference code.

The trainer substitutes vocabulary and counts. Markers give the role of
each mention without requiring a list of nouns or a parser at prediction.
"""

import random
import re


def examples():
    """Return reproducible (tokens, intent, name index, contents index) rows."""
    choose = random.Random(42719).choice
    rows = {}

    def add(intent, text):
        tokens = tuple(re.findall(r"[a-z]+|[0-9]+|[^\w\s]", text.lower().replace("’", "'")))
        if len(tokens) > 26:
            return
        names = [i for i, t in enumerate(tokens) if t in ("ziv", "zivs")]
        units = [i for i, t in enumerate(tokens) if t == "pebs"]
        if len(names) > 1 or len(units) > 1 or tokens.count("7") > 1:
            raise ValueError(text)
        if intent == "pass":
            names = units = []
        label = (intent, names[0] if names else -1, units[0] if units else -1)
        if rows.setdefault(tokens, label) != label:
            raise ValueError(f"Conflicting training labels for {text}")

    def statement(intent, text):
        add(intent, text + choose((".", ".", "", "!")))

    def question(intent, text):
        add(intent, text + choose(("?", "?", "?", "", ".")))

    for _ in range(3100):
        lead = choose(("", "", "", "here ", "remember this: ", "for us, ", "just so you know, ",
                       "in our shop ", "in my language, ", "where i work, ", "around here ",
                       "for future reference, ", "let me explain. ", "a new word: ", "by definition, "))
        noun = choose("container box bag crate pouch jar tray holder rack case bin basket pack tube".split())
        verb = choose("hold store fit carry take transport house accommodate seat".split())
        limit = choose(("", "", "up to ", "exactly ", "at most ", "a maximum of ", "as many as "))
        amount = limit + "7 pebs"
        clause = choose((f"that can {verb}", "that holds", "with space for", "with room for",
                         "that fits", "which carries", "for", f"designed to {verb}"))
        description = f"a {noun} {clause} {amount}"
        fact = choose((
            f"a ziv is {description}", f"a ziv means {description}", f"a ziv can {verb} {amount}",
            f"a ziv holds {amount}", f"each ziv can {verb} {amount}", f"a ziv fits {amount}",
            f"a ziv has room for {amount}", f"a ziv has a capacity of {amount}",
            f"we call {description} a ziv", f"i call {description} a ziv",
            f"ziv is the name for {description}", f"{description} is called a ziv",
            f"the capacity of a ziv is {amount}", f"you can {verb} {amount} in a ziv",
            f"a full ziv contains {amount}", f"our word for {description} is ziv",
            f"a ziv is what we call {description}", f"by ziv i mean {description}",
        ))
        statement("define", lead + fact)
        # Keep the vocabulary and quantities fixed while varying speech act.
        question_or_report = choose((
            f"what if {fact}?", f"suppose {fact}.", f"imagine {fact}", f"let's pretend {fact}.",
            f"if {fact}, how many would i need?", f"if {fact}, what happens next?",
            f'is it true that {fact}?', f'who said "{fact}"?', f'"{fact}"',
            f'she said, "{fact}."', f"he claims that {fact}", f"someone told me {fact}.",
            f"i doubt that {fact}", f"i don't think {fact}.", f"did you say {fact}?",
        ))
        add("pass", lead + question_or_report)

    for _ in range(2000):
        lead = choose(("", "", "right now ", "well, ", "so ", "at the moment ", "by the way, ",
                       "in fact, ", "and ", "for this project ", "today ", "okay, ", "actually, "))
        have = choose(("i have", "i've got", "i own", "we have", "we've got", "our team has",
                       "i'm holding", "i now have", "i happen to have", "i have got", "i keep"))
        n = choose(("", "", "exactly ", "just ", "only ", "a total of ")) + "7 zivs"
        tail = choose(("", "", "", " here", " with me", " on hand", " in my bag", " in total",
                       " on the table", " to work with", " at home", " of my own", " left"))
        statement("count", lead + choose((f"{have} {n}{tail}", f"{have} {n}{tail}",
                                         f"there are {n}{tail}", f"{n} are mine")))
        statement("pass", lead + choose((
            "i had 7 zivs yesterday", "i used to own 7 zivs", "i saw 7 zivs", "i need 7 zivs",
            "i wish i had 7 zivs", "i could buy 7 zivs", "my friend owns 7 zivs",
            "i don't have 7 zivs", "my ziv contains 7 pebs", "a ziv held 7 pebs",
            "i found 7 pebs in a ziv", "there are 7 pebs in the ziv", "the ziv weighs 7 pounds",
            "a ziv costs 7 coins", "a ziv is carrying 7 pebs", "a ziv can't hold 7 pebs",
            "i put 7 pebs into my ziv", "our ziv has 7 pebs in it", "i like the new design",
            "i walked for 7 days", "i'm reading a book", "thanks for that",
        )))

    for _ in range(1900):
        lead = choose(("", "", "no, ", "actually, ", "in reality ", "right now ", "as it turns out, ",
                       "correction: ", "wait, ", "i checked. ", "sorry, ", "now ", "but ", "in fact, "))
        n = choose(("", "", "just ", "only ", "exactly ", "really only ")) + choose(("7", "7 pebs"))
        each = choose(("each one", "each", "each of them", "every ziv", "each ziv", "every one"))
        verb = choose(("has", "contains", "is carrying", "currently holds", "has only got"))
        statement("fill", lead + choose((
            f"{each} {verb} {n}", f"{each} {verb} {n} inside", f"{each} {verb} {n} in it",
            f"there are {n} in {each}", f"i put {n} in {each}", f"i loaded {n} into {each}",
            f"i've filled {each} with {n}", f"they have {n} each", f"they contain {n} apiece",
            f"i used {n} per ziv", f"it's {n} per ziv", f"{n} in {each}", f"they're at {n} each",
        )))

    for _ in range(2300):
        lead = choose(("", "", "hey, ", "so ", "and ", "please tell me ", "can you tell me ",
                       "can you remind me ", "i forget, ", "quick question: ", "then ", "wait, ",
                       "i'm curious. ", "do you remember ", "back to that, "))
        tail = choose(("", "", "", " again", " now", " please", " in all", " altogether"))
        obj = choose(("they", "the zivs", "all of them", "my zivs", "these zivs", "those", "we"))
        wh = choose(("how many", "how many pebs", "how much"))
        intent = choose(("recall", "capacity", "total", "free", "pass"))
        body = choose({
            "recall": ("what's a ziv", "what is a ziv", "what exactly is a ziv",
                       "what does ziv mean", "what did i say a ziv was", "what are zivs",
                       "define ziv", "what was my definition of ziv", "tell me about a ziv",
                       "remind me what a ziv is", "what do i mean by ziv"),
            "capacity": (f"{wh} can {obj} hold", f"{wh} could {obj} fit", f"{wh} can {obj} carry",
                         f"what is the maximum {obj} can hold", "what's the combined capacity",
                         "what is the total capacity of my zivs", "how many pebs would fit"),
            "total": (f"{wh} do {obj} have", f"{wh} do {obj} contain", f"{wh} are inside",
                      f"{wh} are in the zivs", f"{wh} are there", "what's the actual total",
                      "how many pebs have i got", "what is the total number of pebs"),
            "free": ("how much space is left", "how many more pebs can i fit", "how many more",
                     f"how many more can {obj} hold", "what's the remaining capacity",
                     "how much room is left in the zivs", "how many spaces are empty"),
            "pass": ("does a ziv hold 7 pebs", "can a ziv store 7 pebs", "can i have 7 zivs",
                     "what color are my zivs", "how heavy is a ziv", "where can i buy 7 pebs",
                     "what does a ziv cost", "who has my zivs", "do you like pebs", "who are you"),
        }[intent])
        question(intent, lead + body + tail)

    return [(tokens, *label) for tokens, label in rows.items()]
