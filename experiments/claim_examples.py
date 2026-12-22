"""Compositional supervision for the status, source and content of a claim."""

from random import Random

from concepts import LIMIT, tokenize
from relation_examples import AMOUNTS, STATES, _conditions, _other_negatives, _definitions
from relation_types import CONDITIONS

# Markers identify training addresses only. Riva and Belo can occupy either position.
MARKERS = {"ziv", "dax", "peb", "pebs", "riva", "belo"}

COUNTS = {
    "gt": ("exceeds 7", "is greater than 7", "is over 7", "is above 7", "is more than 7"),
    "lt": ("is below 7", "is under 7", "falls short of 7", "is less than 7"),
    "eq": ("is 7", "equals 7", "is exactly 7", "is equal to 7"),
    "le": ("is at most 7", "doesn't exceed 7", "is no more than 7", "is 7 or less"),
    "ge": ("is at least 7", "is 7 or more", "is no less than 7", "reaches or exceeds 7"),
}
EXTRA = {
    "full": ("has no room for another peb", "cannot take another peb",
             "can't fit another peb", "has no space left", "is holding all it can"),
    "empty": ("is holding nothing", "doesn't contain any pebs", "has nothing in it",
              "has no pebs inside", "is completely bare", "has nothing inside"),
    "partial": ("is neither full nor empty", "isn't full or empty", "is only partially filled",
                "contains some pebs but has room", "isn't empty and isn't full"),
    "not_full": ("can still take a peb", "has space for another peb", "has room for more pebs",
                 "can fit another peb", "isn't filled to capacity", "is short of full",
                 "isn't full, even if empty", "is not completely full, including when empty"),
}
SOURCES = (
    "riva said that {}", "riva claims {}", "riva says {}", "according to riva, {}",
    "riva wrote '{}'", "i heard from riva that {}", "riva thinks that {}",
    "riva's rule is that {}", "in riva's words, {}", "riva told me {}",
    "my friend riva says that {}", "i was told by riva that {}", "riva believes {}",
    "riva suggested that {}", "riva insists that {}", "riva argues that {}",
    "'{}', riva explained", "as riva puts it, {}", "the rule riva gave me is {}",
    "riva said to belo that {}", "belo heard from riva that {}", "riva told belo {}",
    "belo was told by riva that {}", "belo learned from riva that {}", "riva taught belo that {}",
    "riva explained to belo that {}", "belo was informed by riva that {}",
    "in a note to belo, riva said {}", "in a note from riva, belo read that {}",
    "riva informed belo that {}", "riva reminded belo that {}", "belo was reminded by riva that {}",
    "belo was taught by riva that {}", "riva assured belo that {}", "belo was assured by riva that {}",
    "riva wrote to belo that {}", "belo read in a letter from riva that {}",
    "riva mentioned to belo that {}", "belo was notified by riva that {}",
    "belo got this from riva: {}", "riva gave belo this rule: {}",
    "to belo, riva said '{}'", "from riva, belo learned '{}'", "riva told belo, '{}'",
    "belo listened as riva said {}", "riva told belo the rule: {}", "riva warned belo that {}",
)
WRAPPERS = {
    "assert": ("{}", "{}", "{}", "we say {}", "by definition, {}", "the rule is that {}",
               "here's the rule: {}", "in this game, {}", "i say {}", "for us, {}",
               "remember that {}", "use this rule: {}", "let's agree that {}"),
    "ask": ("is it true that {}?", "did you say {}?", "can you confirm that {}?",
            "would you agree that {}?", "is the rule that {}?", "do you think {}?",
            "do we know if {}?", "could you check whether {}?", "is this right: {}?",
            "what if {}?", "is this a rule: {}?", "can you tell me if {}?",
            "what would happen if {}?", "{}, right?", "i want to know if {}?"),
    "uncertain": ("maybe {}", "perhaps {}", "it could be that {}", "i wonder whether {}",
                  "nobody knows whether {}", "it isn't clear if {}", "i'm unsure if {}",
                  "i can't tell if {}", "who knows whether {}", "i suspect that {}",
                  "i'm not sure that {}", "i guess {}", "we don't know whether {}",
                  "i don't know if {}", "it's possible that {}", "i'm uncertain whether {}",
                  "there's some doubt about whether {}", "i'm guessing {}",
                  "it remains unclear whether {}", "i think {} but i could be wrong",
                  "{} but i'm not certain", "suppose {}", "imagine that {}"),
    "deny": ("i deny that {}", "it's false that {}", "i reject the claim that {}",
             "it isn't true that {}", "it's wrong to say that {}", "don't assume {}",
             "i never said that {}", "we do not accept the rule that {}", "i disagree that {}",
             "it's a myth that {}", "the claim that {} is false", "it is not the case that {}",
             "i'm not saying that {}", "forget the idea that {}", "we reject this: {}",
             "it would be a mistake to say {}", "we no longer say {}", "i don't agree that {}",
             "i won't accept that {}", "ignore this rule: {}", "{} is not our rule"),
    "report": SOURCES,
    "assistant": ("you said that {}", "according to you, {}", "you told me {}",
                  "you mentioned that {}", "your rule was that {}", "you wrote '{}'",
                  "you claimed that {}", "earlier you said {}", "you explained that {}",
                  "i heard you say {}", "i recall you saying {}", "you said, '{}'"),
}


def phrase(op, rng, conditions, kind):
    choose = rng.choice
    predicate, noun = choose(conditions[op])
    if op in STATES and rng.random() < .38:
        predicate = choose(EXTRA[op])
        noun = "ziv that " + predicate
    det = choose(("a", "a", "any", "every", "each"))
    source = det + " ziv"
    target = choose(("a dax", "dax", "a dax"))
    link = choose(("if", "when", "whenever", "once", "provided that", "as soon as"))
    assign = choose(("is", "becomes", "counts as", "is called", "qualifies as",
                     "is considered", "gets called", "is labeled", "turns into"))
    lhs = f"{source} {assign} {target}"
    rhs = f"{det} {noun}"
    options = [
        f"{lhs} {link} it {predicate}", f"{rhs} {assign} {target}",
        f"{target} is {rhs}", f"{target} is what we call {rhs}",
        f"{link} {source} {predicate}, it {assign} {target}",
        f"{link} {source} {predicate} we call it {target}",
        f"we call {source} {target} {link} it {predicate}",
        f"we call {rhs} {target}", f"the name for {rhs} is {target}",
        f"the term dax applies to {rhs}", f"we use dax for {rhs}",
        f"by {target} i mean {rhs}", f"{target} means {rhs}",
        f"when {source} {predicate}, we consider it {target}",
    ]
    if op in AMOUNTS:
        amount = choose(AMOUNTS[op])
        if amount.startswith("7 "):
            qty = amount.replace("7", "7 pebs")
        else:
            qty = amount + " pebs"
        compare = choose(COUNTS[op])
        number = choose(("the number of pebs", "its peb count", "the peb count", "the count of pebs inside"))
        options.extend((
            f"{qty} make {source} {target}", f"{qty} in {source} make it {target}",
            f"{qty} turn {source} into {target}", f"with {qty}, {lhs}",
            f"{source} with {qty} {assign} {target}",
            f"{link} there are {qty} in {source}, it {assign} {target}",
            f"{lhs} {link} {number} {compare}", f"{link} {number} in {source} {compare}, it is {target}",
            f"{qty} inside {source} means it is {target}",
        ))
    else:
        options.append(f"{link} it {predicate}, {lhs}")
    if kind == "assert" and rng.random() < .18:
        return choose((f"call {source} {target} {link} it {predicate}", f"call {rhs} {target}",
                       f"classify {rhs} as {target}", f"label {rhs} {target}",
                       f"{link} {source} {predicate}, call it {target}"))
    if kind == "ask" and rng.random() < .55:
        return choose((f"is {rhs} {target}?", f"does {source} count as {target} {link} it {predicate}?",
                       f"{link} {source} {predicate}, is it {target}?",
                       f"would you call {rhs} {target}?", f"does {rhs} become {target}?"))
    if kind == "deny" and rng.random() < .4:
        return choose((f"{rhs} is not {target}", f"{source} isn't {target} {link} it {predicate}",
                       f"{rhs} doesn't count as {target}", f"we don't call {rhs} {target}",
                       f"don't call {rhs} {target}", f"{source} never becomes {target} {link} it {predicate}"))
    if kind == "uncertain" and rng.random() < .35:
        return choose((f"{rhs} might be {target}", f"{rhs} could be {target}",
                       f"{source} may be {target} {link} it {predicate}",
                       f"i'm not sure i'd call {rhs} {target}"))
    return choose(WRAPPERS[kind]).format(choose(options))


def examples(paired=False):
    rng = Random(346)
    rows = {}
    conditions = {op: list(_conditions(op)) for op in CONDITIONS}

    def add(text, kind="other", op="other"):
        tokens = tokenize(text)
        if len(tokens) > LIMIT:
            return
        unit = "peb" if "peb" in tokens else "pebs"
        words = ("ziv", "dax", "7", unit, "riva")
        addresses = tuple(tokens.index(w) if w in tokens and kind != "other" else -1 for w in words)
        target = (kind, op, addresses)
        if rows.setdefault(tokens, target) != target:
            raise ValueError(f"Conflicting claim {tokens}")

    for op in CONDITIONS:
        for kind, count in (("assert", 2450), ("deny", 900), ("uncertain", 900),
                            ("report", 1350), ("assistant", 500), ("ask", 900)):
            goal = len(rows) + count
            for _ in range(count * 10):
                text = phrase(op, rng, conditions, kind)
                if rng.random() < .22:
                    text = rng.choice(("here, ", "well, ", "so ", "in this game ", "also, ",
                                       "by the way, ", "on the chart, ", "for this puzzle, ")) + text
                if not text.endswith("?"):
                    text += rng.choice(("", ".", ".", ".", "!"))
                add(text, kind, op)
                if len(rows) == goal:
                    break
            else:
                raise ValueError(f"Insufficient {op} {kind}")
    for text in (*_other_negatives(), *_definitions()):
        for prefix in ("", "actually ", "remember, ", "in this game "):
            add(prefix+text+rng.choice(("", ".", "?")))
    for _ in range(5200):
        op = rng.choice(CONDITIONS)
        predicate, noun = rng.choice(conditions[op])
        text = rng.choice((
            f"a ziv is a dax only if it {predicate}", f"only if a ziv {predicate} is it a dax",
            f"a {noun} is near a dax", f"i saw a {noun} and a dax",
            f"i have a {noun}", f"a ziv {predicate}", f"does a ziv {predicate}?",
            f"a {noun} used to be a dax", f"i found a {noun} next to a dax",
            f"a ziv {predicate} but i have a dax", f"my ziv {predicate}",
            f"what do we call a {noun}?", f"what makes a ziv a dax?",
            f"a ziv is a dax if it {predicate} and is red",
            f"if a ziv {predicate}, how many more pebs will fit",
            f"translate the words 'a {noun} is a dax'", f"the book mentions a {noun}",
        ))
        add(text+rng.choice(("", ".", "?")))
    if paired:
        for op in CONDITIONS:
            for _ in range(1800):
                text = simple(op, conditions[op], rng)
                add(text + rng.choice((".", "", ".")), "assert", op)
                kind = rng.choice(("deny", "ask", "uncertain", "report", "assistant"))
                wrapper = rng.choice(WRAPPERS[kind])
                add(wrapper.format(text) + ("" if wrapper.endswith("?") else "."), kind, op)
                if rng.random() < .22:
                    wrapper = rng.choice((
                        "my friend asked if {}", "she asked whether {}", "the child asked if {}",
                        "i once believed {}", "even if {}, it wouldn't matter",
                        "they wondered if {}", "check this sentence: '{}'", "they said {}",
                        "the poster reads '{}'", "the story said {}", "she denied that {}",
                        "a friend suggested {}", "he thinks {}", "i heard a rumor that {}",
                    ))
                    add(wrapper.format(text))
    return [(tokens, *target) for tokens, target in rows.items()]


def simple(op, conditions, rng):
    pick = rng.choice
    link = pick(("when", "if", "whenever", "once", "as soon as"))
    target = pick(("a dax", "an dax", "dax", "a dax"))
    pred, noun = pick(conditions)
    if op == "not_full" and rng.random() < .36:
        pred = pick(("isn't full", "is not full", "isn't at capacity", "still has room"))
        if rng.random() < .6:
            pred += pick((", even an empty one", ", even if empty", ", even if it's empty"))
    if op in ("full", "not_full") and rng.random() < .22:
        room = pick(("room", "space"))
        if op == "full":
            room = "no " + room
        return f"{link} there is {room} for another peb in a ziv, it is {target}"
    if op == "empty":
        noun = pick(("empty ziv", "ziv holding nothing", "ziv without pebs", noun))
    article = "an" if noun.startswith("e") else "a"
    verb = pick(("is", "is", "becomes", "counts as", "is called"))
    full = f"{article} {noun}"
    clause = "it " + pred
    if pred.startswith("is ") and rng.random() < .5:
        clause = "it's " + pred[3:]
    return pick((f"a ziv {verb} {target} {link} {clause}", f"{full} {verb} {target}",
                 f"{link} a ziv {pred}, it {verb} {target}", f"{target} is {full}",
                 f"call {full} {target}", f"{link} {clause}, a ziv {verb} {target}",
                 f"{link} a ziv {pred}, mark it as {target}",
                 f"{target} is what we call {full}", f"we say a ziv {verb} {target} {link} {clause}"))
