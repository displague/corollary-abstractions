"""Synthetic training utterances for the relation reader.

The five nonce words mark roles only during generation. List values use 7
and the optional count is the actual length of the list.
"""
from itertools import product
from random import Random

from concepts import tokenize


STATES = {
    "full": ("full", "completely full", "filled to capacity", "at capacity",
             "filled all the way", "filled to the brim", "entirely full",
             "totally full", "at its maximum capacity", "packed full"),
    "empty": ("empty", "completely empty", "totally empty", "entirely empty",
              "devoid of pebs", "empty of pebs"),
    "partial": ("partly full", "partially full", "partly filled", "partially filled",
                "neither full nor empty", "neither empty nor full", "only partly full",
                "somewhere between empty and full", "not empty and not full",
                "filled partway", "not quite full but not empty"),
    "not_full": ("not full", "not completely full", "not yet full", "below capacity",
                 "under capacity", "short of capacity", "less than full",
                 "not at capacity", "not filled to capacity", "not entirely full"),
}
EXTRA = {
    "full": ("has no room left", "cannot hold any more pebs", "has reached capacity"),
    "empty": ("contains nothing", "holds no pebs", "has no pebs", "contains no pebs",
              "has nothing inside", "has nothing in it"),
    "partial": ("contains some pebs but is not full", "has some pebs and room for more",
                "has pebs in it but isn't full"),
    "not_full": ("isn't full", "has room for more", "still has space", "isn't at capacity",
                 "can fit more pebs", "has space left", "has room left"),
}
AMOUNTS = {
    "gt": ("more than 7", "over 7", "above 7", "greater than 7", "strictly more than 7",
           "in excess of 7", "strictly above 7"),
    "ge": ("at least 7", "no fewer than 7", "7 or more", "7 or above", "no less than 7",
           "not less than 7", "a minimum of 7", "7 or higher"),
    "lt": ("less than 7", "fewer than 7", "under 7", "below 7", "strictly fewer than 7",
           "strictly less than 7"),
    "le": ("at most 7", "no more than 7", "7 or fewer", "7 or less", "7 or below",
           "not more than 7", "a maximum of 7", "7 or lower"),
    "eq": ("exactly 7", "precisely 7", "just 7", "7", "only 7"),
}


def _conditions(action):
    """Yield a predicate for clause frames and a description for noun frames."""
    if action in STATES:
        for state in STATES[action]:
            yield f"is {state}", f"ziv that is {state}"
            if state in ("full", "empty", "totally full", "totally empty", "partly full",
                         "partially full", "partly filled", "partially filled",
                         "completely full", "completely empty"):
                yield f"is {state}", f"{state} ziv"
        for verb in EXTRA[action]:
            yield verb, f"ziv that {verb}"
    else:
        for quantity, unit in product(AMOUNTS[action], (" pebs", "")):
            phrase = quantity + unit
            for verb in ("has", "contains", "holds", "currently has"):
                yield f"{verb} {phrase}", f"ziv that {verb} {phrase}"
            yield f"has {phrase} inside", f"ziv with {phrase}"
            yield f"has {phrase} in it", f"ziv with {phrase} in it"
            yield f"has a count of {phrase}", f"ziv containing {phrase}"


def _simple_rules(action):
    for _, noun in _conditions(action):
        for det in ("a", "any", "every"):
            subject = f"{det} {noun}"
            for verb in ("is", "counts as", "qualifies as", "is called", "is known as",
                         "becomes", "is considered", "is classified as", "is also"):
                yield f"{subject} {verb} a dax"
            for verb in ("call", "we call", "i call", "let's call", "name", "we name"):
                yield f"{verb} {subject} a dax"
            for verb in ("label", "classify", "treat", "count", "think of", "we classify"):
                yield f"{verb} {subject} as a dax"
            for verb in ("is", "means", "refers to", "is defined as", "is what we call"):
                yield f"a dax {verb} {subject}"
            yield f"we use the word dax for {subject}"
            yield f"dax is the name for {subject}"
            yield f"define a dax as {subject}"
            yield f"let a dax be {subject}"
            yield f"dax means {subject}"
            yield f"we use dax to mean {subject}"
            yield f"the label dax applies to {subject}"
            yield f"a dax is simply {subject}"
            yield f"a dax is another name for {subject}"


def _clauses(action):
    for predicate, _ in _conditions(action):
        for link in ("if", "when", "whenever", "provided that", "once"):
            for result in ("it is a dax", "it's a dax", "it's called a dax", "it counts as a dax",
                           "we call it a dax", "call it a dax", "then it becomes a dax",
                           "it qualifies as a dax", "classify it as a dax"):
                for sep in (", ", " "):
                    yield f"{link} a ziv {predicate}{sep}{result}"
            for result in ("a ziv is a dax", "a ziv is called a dax", "a ziv counts as a dax",
                           "we call a ziv a dax", "call a ziv a dax", "a ziv becomes a dax",
                           "a ziv qualifies as a dax", "a ziv is considered a dax",
                           "a ziv is known as a dax", "classify a ziv as a dax"):
                yield f"{result} {link} it {predicate}"


def _definitions():
    for subject in ("a ziv", "each ziv", "every ziv", "any ziv", "my ziv", "the ziv"):
        for unit in ("7 pebs", "exactly 7 pebs"):
            for verb in ("holds", "can hold", "fits", "has room for", "can fit", "takes",
                         "has a capacity of", "can store", "can contain", "is full with",
                         "is a container that holds", "is a box that can hold",
                         "is designed to hold", "has space for", "has a maximum capacity of"):
                yield f"{subject} {verb} {unit}"
            for verb in ("fit in", "fit inside", "fill", "can fit in", "are enough to fill"):
                yield f"{unit} {verb} {subject}"
            yield f"the capacity of {subject} is {unit}"
            yield f"it takes {unit} to fill {subject}"
        for verb in ("contains", "has", "holds"):
            yield f"{subject} is full when it {verb} 7 pebs"
            yield f"when full, {subject} {verb} 7 pebs"
        yield f"{subject} can hold up to 7 pebs"
        yield f"{subject} holds at most 7 pebs"


def _observations():
    frames = (
        "{s} contain {v}", "{s} have {v}", "{s} hold {v}", "{s} now contain {v}",
        "{s} have {v} in them", "{s} have {v} respectively", "{s} contain {v}, respectively",
        "i have {s} with {v}", "i've got {s} holding {v}", "there are {s} containing {v}",
        "i filled {s} with {v}", "inside {s} there are {v}", "in {s} i have {v}",
        "the counts for {s} are {v}", "the contents of {s} are {v}", "{s}: {v}",
        "here are {s}: {v}", "{s} currently hold {v}", "{s} with {v}",
        "i have {s}. they contain {v}", "i have {s}: {v}", "{s} holding {v}",
    )
    for n, join, unit in product(range(2, 6), (", ", " and ", ", and ", "; "), ("", " pebs")):
        values = ", ".join(["7"] * (n-1)) + join + "7" + unit
        for det, frame in product(("", "3 ", "my ", "my 3 ", "the ", "the 3 "), frames):
            yield frame.format(s=det + "zivs", v=values)


def _questions():
    for label in ("a dax", "the term dax", "the word dax", "dax"):
        for frame in ("what is {}", "what's {}", "what does {} mean", "can you define {}",
                      "what do you mean by {}", "what was {} again", "remind me what {} means",
                      "how do you define {}", "how would you describe {}",
                      "what is the definition of {}", "can you explain {}"):
            yield frame.format(label)
    for frame in ("what counts as a dax", "what qualifies as a dax", "what makes a dax",
                  "what makes a ziv a dax", "when is a ziv a dax", "what makes something a dax",
                  "what do we call a dax", "what are daxs", "how do i recognize a dax"):
        yield frame
    for group in ("", " of them", " of these", " of those", " of the zivs",
                  " of my zivs", " of these zivs", " zivs", " of our zivs", " of the above"):
        for verb in ("are", "count as", "qualify as", "are called", "would be",
                     "are considered", "are classified as", "are actually"):
            yield f"how many{group} {verb} daxs"
    for end in ("", " here", " in all", " in total", " now", " this time", " so far"):
        for frame in ("how many daxs are there", "how many daxs do i have",
                      "how many daxs do we have", "count the daxs", "how many daxs",
                      "what is the number of daxs", "how many daxs can you count",
                      "what's the dax count", "give me the number of daxs"):
            yield frame + end


def _rejected_rules():
    for action in (*STATES, *AMOUNTS):
        for predicate, noun in _conditions(action):
            claim = f"a {noun} is a dax"
            yield f"a ziv is a dax only if it {predicate}"
            yield f"only if a ziv {predicate} can it be a dax"
            yield f"is a {noun} a dax?"
            yield f"would you call a {noun} a dax?"
            yield f"if a ziv {predicate}, is it a dax?"
            yield f"what if {claim}?"
            yield f"what would happen if a {noun} were a dax?"
            yield f"if a ziv {predicate}, it might be a dax"
            yield f"a {noun} used to be called a dax"
            yield f"a {noun} was once a dax"
            yield f"a {noun} is not a dax"
            yield f"don't call a {noun} a dax"
            yield f"we no longer call a {noun} a dax"
            yield f"i never said {claim}"
            yield f"it is false that {claim}"
            yield f'she said "{claim}"'
            yield f'what does "{claim}" mean?'
            yield f'suppose {claim}'
            yield f"maybe {claim}"


def _other_negatives():
    for prop in ("red", "blue", "broken", "heavy", "large", "small", "tall", "round",
                 "clean", "open", "almost full", "nearly empty", "made of wood", "new"):
        yield f"a ziv that is {prop} is a dax"
        yield f"a dax is a ziv that is {prop}"
        yield f"call a ziv a dax if it is {prop}"
        yield f"if a ziv is {prop}, we call it a dax"
    yield "does a ziv really hold 7 pebs or is that wrong?"
    for verb in ("contains", "holds", "can hold", "has", "fits"):
        yield f"a ziv never {verb} 7 pebs"
        yield f"it is not true that a ziv {verb} 7 pebs"
        yield f'he wrote "a ziv {verb} 7 pebs"'
        yield f"what if a ziv {verb} 7 pebs?"
        yield f"when a ziv {verb} 7 pebs, let me know"
    for values in ("7 and 7", "7, 7 and 7", "7, 7, 7, 7", "7, 7, 7, 7 and 7"):
        yield f"the prices of my zivs are {values}"
        yield f"my scores are {values}"
        yield f"do the zivs contain {values} pebs?"
        yield f"my 3 zivs used to hold {values} pebs"
        yield f"i have {values} pebs but no zivs"
        yield f"imagine 3 zivs with {values} pebs"
        yield f"i measured the zivs at {values} inches"
    for condition in ("is red", "is broken", "belongs to me", "is not empty", "is heavy",
                      "has about 7 pebs", "contains roughly 7 pebs", "is almost full",
                      "has an even number of pebs", "has between 3 and 7 pebs"):
        yield f"a ziv is called a dax when it {condition}"
        yield f"when a ziv {condition}, it counts as a dax"
        yield f"a ziv that {condition} qualifies as a dax"
        yield f"we call a ziv a dax if it {condition}"
        yield f"a dax is a ziv that {condition}"
    for verb in ("is", "sounds", "looks", "seems"):
        for adj in ("interesting", "nice", "wrong", "strange", "great", "fine"):
            yield f"that {verb} {adj}"
    yield from ("how are you?", "hello", "thanks for that", "i like the name dax",
                "tell me a joke", "is that a dax?", "is a dax full?",
                "what color is a dax?", "how big is a dax?", "i saw a dax yesterday",
                "the ziv is full", "my ziv is empty", "i have 3 zivs", "i need 7 pebs",
                "do you remember my zivs?", "i dropped a full ziv", "i forgot the word",
                "how many zivs are empty?", "a dax and a ziv are different",
                "a full ziv is next to a dax", "a ziv contains a dax", "i lost my dax")


def examples():
    rng = Random(3289)
    rows = {}
    starts = ("", "now ", "okay, ", "so ", "here ", "in this game, ", "remember, ",
              "for this exercise, ", "as a reminder, ", "by the way, ", "well, ", "also, ",
              "in our example, ", "just to clarify, ", "in this case, ", "for us, ")

    def add(action, utterances, size):
        pool = list(dict.fromkeys(utterances))
        remaining = size
        # Spread dialogue lead-ins across all classes, including small pools.
        offsets = {phrase: rng.randrange(len(starts)) for phrase in pool}
        for turn in range(len(starts) + 1):
            rng.shuffle(pool)
            for phrase in pool:
                prefix = starts[(offsets[phrase] + turn) % len(starts)]
                if not turn and rng.random() < .6:
                    prefix = ""
                if action == "observe" and rng.random() < .35:
                    phrase += rng.choice((". how many are daxs?", ". how many daxs?",
                                          ", how many of them count as daxs?",
                                          ". how many qualify?", ". count the daxs."))
                elif not phrase.endswith("?"):
                    phrase += rng.choice(("", "?", "?") if action == "ask" else ("", "."))
                tokens = tokenize(prefix + phrase)
                if action == "observe":
                    tokens = tuple(str(tokens.count("7")) if w == "3" else w for w in tokens)
                if tokens in rows:
                    continue
                source = target = count = -1
                if action == "ask":
                    source = tokens.index("dax" if "dax" in tokens else "daxs")
                elif action != "pass":
                    source = tokens.index("zivs" if action == "observe" else "ziv")
                    if action in ("define", "observe"):
                        target = tokens.index("pebs") if "pebs" in tokens else -1
                    else:
                        target = tokens.index("dax")
                    number = str(tokens.count("7")) if action == "observe" else "7"
                    count = tokens.index(number) if number in tokens else -1
                rows[tokens] = (tokens, action, source, target, count)
                remaining -= 1
                if not remaining:
                    return
        raise ValueError(f"too few distinct examples for {action}")

    for action in (*STATES, *AMOUNTS):
        add(action, _simple_rules(action), 1280)
        add(action, _clauses(action), 768)
    add("define", _definitions(), 2048)
    add("observe", _observations(), 2048)
    add("ask", _questions(), 2048)
    add("pass", _rejected_rules(), 6144)
    add("pass", _other_negatives(), 2048)
    result = list(rows.values())
    rng.shuffle(result)
    return result
