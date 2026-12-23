"""Synthetic supervision for the first message, independent of the test writers.

Registered before validation: expect 5,000–9,000 distinct masked stories, all
accepted by the reader, with zero conflicting plans. Expect equal support for
each divisor position, both target factors at each position, both directions
of subtraction and division, and all seven operations at the same numbers.
A rule seeing only the number of literals should get under half the plans.
These are construction checks. They do not measure transfer to new writers.

Only the generator sees the slots. A is the amount, B the basis of a rate,
and X a new quantity or incidental detail. The reader receives plain prose.
"""

from string import Formatter


A, B, X = "{a}", "{b}", "{x}"

# Regular plurals. The last word relates the amount to the basis.
_DOMAINS = (
    ("Mara", "bakes", "bake", "muffin", "hour", "in"),
    ("Ivo", "reads", "read", "page", "minute", "in"),
    ("Pia", "sews", "sew", "shirt", "day", "in"),
    ("Dev", "assembles", "assemble", "radio", "week", "in"),
    ("Uma", "prints", "print", "label", "second", "in"),
    ("Jin", "saves", "save", "dollar", "month", "in"),
    ("Kai", "cycles", "cycle", "mile", "hour", "in"),
    ("Ruth", "sorts", "sort", "parcel", "minute", "in"),
    ("Teo", "packs", "pack", "pear", "bag", "in"),
    ("Zoe", "arranges", "arrange", "chair", "row", "in"),
    ("Hal", "plants", "plant", "seed", "pot", "in"),
    ("Leo", "stores", "store", "photo", "album", "in"),
    ("Nora", "ships", "ship", "book", "crate", "in"),
    ("Ada", "wraps", "wrap", "cookie", "bundle", "in"),
    ("Otis", "stacks", "stack", "plate", "pile", "in"),
    ("Ben", "carries", "carry", "bottle", "trip", "in"),
    ("Ari", "buys", "buy", "ticket", "dollar", "for"),
    ("Cam", "collects", "collect", "point", "win", "for"),
    ("Sol", "gets", "get", "stamp", "token", "for"),
    ("Eli", "earns", "earn", "dollar", "shift", "for"),
    ("Nia", "receives", "receive", "coin", "task", "for"),
    ("Roy", "uses", "use", "egg", "cake", "for"),
    ("Bea", "orders", "order", "tile", "panel", "for"),
    ("Max", "cuts", "cut", "strip", "kite", "for"),
)

_TIMES = {"hour", "minute", "day", "week", "second", "month"}
_VALUES = ((24, 6, 12), (36, 12, 24), (60, 15, 20), (120, 30, 48))


def _facts(domain, reverse):
    """Two equivalent orientations of the same quantity correspondence."""
    who, does, do, item, unit, prep = domain
    a, b = f"{A} {item}s", f"{B} {unit}s"
    if reverse:
        return (
            f"{prep.capitalize()} {b}, {who} {does} {a}.",
            f"{who} needs {b} to {do} {a}.",
            f"The rate is {b} for every {a}.",
            f"It takes {b} for {who} to {do} {a}.",
            f"Every {b} corresponds to {a}.",
            f"{who} uses {b} for {a}.",
            f"Given {b}, {who} can {do} {a}.",
            f"We count {b} for each set of {a}.",
            f"{b} go with {a} at the usual rate.",
        )
    return (
        f"{who} {does} {a} {prep} {b}.",
        f"{who} can {do} {a} {prep} {b}.",
        f"The rate is {a} per {b}.",
        f"{who} can {do} {a} with {b}.",
        f"{who} reports {a} for every {b}.",
        f"To {do} {a}, {who} needs {b}.",
        f"{a} correspond to {b}.",
        f"{who} averages {a} {prep} {b}.",
        f"We count {a} for each set of {b}.",
    )


def _questions(domain, target):
    who, _, do, item, unit, prep = domain
    if target == "a":
        result, given = f"{item}s", f"{X} {unit}s"
        ask = f"How many {result} can {who} {do}"
    else:
        result, given, prep = f"{unit}s", f"{X} {item}s", "for"
        ask = f"How many {result} will {who} need"
    duration = target == "b" and unit in _TIMES
    return (
        f"{ask} {prep} {given}?",
        f"How long to {do} {given}?" if duration else f"How many {result} {prep} {given}?",
        f"If we plan on {given}, how many {result} is that?",
        f"What is the number of {result} {prep} {given}?",
        f"We have a figure of {given}. {ask}?",
        f"How many {result} would go with {given} at that rate?",
        f"Suppose the new figure is {given}. How many {result} does that mean?",
        f"Find the number of {result} {prep} {given}.",
        f"How long will {given} take?" if duration else f"How many {result} correspond to {given}?",
        f"The next order calls for {given}. {ask}?",
        f"What would the total be in {result} {prep} {given}?",
        f"{ask} if we change the plan to {given}?",
        f"Count the {result} {prep} {given} at the same rate.",
        f"We are planning for {given} this time. How many {result} in all?",
        f"How many {result} does that work out to {prep} {given}?",
        f"Assume the rate stays fixed. {ask} {prep} {given}?",
        f"The goal is {given}. What is the corresponding total in {result}?",
        f"Tell me how many {result} to expect {prep} {given}.",
    )


def _ratios(domain):
    who, _, _, item, unit, _ = domain
    for target in ("a", "b"):
        questions = _questions(domain, target)
        result, source = (item, unit) if target == "a" else (unit, item)
        for reverse in (False, True):
            facts = _facts(domain, reverse)
            for first in (False, True):
                # A divisor in the middle occurs in two orders. Allocate
                # extra examples to the extremes to balance the marginals.
                middle = (target == "a") ^ first ^ reverse
                for k, q in enumerate(questions[:12 if middle else 18]):
                    fact = facts[k % len(facts)]
                    yield (f"{q} {fact}" if first else f"{fact} {q}"), "ratio", target

            # Put the *new* quantity between the two old observations, too.
            left, right = f"{A} {item}s", f"{B} {unit}s"
            if reverse:
                left, right = right, left
            fresh = f"{X} {source}s"
            for before, after in (("Monday", "Friday"), ("April", "June"), ("May", "July")):
                yield (
                    f"{who} recorded {left} in the {before} log and {fresh} in the {after} log. "
                    f"The {before} entry also shows {right}. How many {result}s go in the "
                    f"{after} log at the same rate?", "ratio", target
                )
                yield (
                    f"The plan for {before} lists {left}. The plan for {after} lists {fresh}. "
                    f"{who} allowed {right} for {before}. How many {result}s for {after} "
                    f"at that rate?", "ratio", target
                )


def _two_parts(left, right, reverse, k, unused=X):
    """Insert an unrelated quantity in a third of these short problems."""
    parts = [right, left] if reverse else [left, right]
    if k % 3 == 2:
        noise = (f"There are {unused} windows.", f"The clock has {unused} markings.",
                 f"We saw {unused} birds.", f"The hall has {unused} doors.")
        parts.insert(k // 3 % 3, noise[k // 3 % len(noise)])
    return " ".join(parts)


def _products(domain):
    who, does, do, item, unit, prep = domain
    a = f"{A} {item}s"
    article = "an" if unit in ("hour", "album") else "a"
    rates = (
        f"{who} {does} {a} per {unit}.",
        f"{who} can {do} {a} {prep} each {unit}.",
        f"{who} averages {a} {article} {unit}.",
        f"Each {unit} accounts for {a}.",
        f"{who} {does} {a} for every {unit}.",
        f"Each {unit}, {who} {does} {a}." if unit in _TIMES else f"We count {a} per {unit}.",
        f"The usual rate is {a} per {unit}.",
        f"{who} can {do} {a} {prep} a single {unit}.",
        f"{who} {does} {a} every {unit}." if unit in _TIMES else f"Every {unit} means {a}.",
    )
    for reverse in (False, True):
        for k, q in enumerate(_questions(domain, "a")):
            yield _two_parts(rates[k % len(rates)], q, reverse, k, unused=B), "mul", "a"
        per_unit = (f"How many {item}s per {unit}?",
                    f"How many {item}s does {who} {do} {prep} each {unit}?",
                    f"What is the average number of {item}s for a single {unit}?")
        for k, fact in enumerate(_facts(domain, reverse)):
            yield f"{fact} {per_unit[k % 3]}", "div", None
        for k, rate in enumerate(rates):
            # The same per-unit language can require division.
            goal = f"{who} wants to {do} {a}."
            text = _two_parts(goal, rate.replace(A, B), reverse, k)
            yield f"{text} How many {unit}s will that take?", "div", None


def _counts(who, other, item):
    noun = "stickers" if item == "mile" else f"{item}s"
    for reverse in (False, True):
        for k, verb in enumerate(("has", "found", "collected")):
            left, right = f"{who} {verb} {A} {noun}.", f"{other} {verb} {B} {noun}."
            for j, (total, difference) in enumerate((
                (f"How many {noun} in all?", f"How many more {noun} for {who} than {other}?"),
                (f"Find the combined number of {noun}.", f"How far ahead is {who} in {noun}?"),
                (f"How many {noun} altogether?", f"How many fewer {noun} for {other} than {who}?"),
                (f"What is their total?", f"How many {noun} would {other} need to match {who}?"),
            )):
                story = _two_parts(left, right, reverse, k + j)
                yield f"{story} {total}", "add", None
                yield f"{story} {difference}", "sub", None
        for k, (gain, loss) in enumerate((("got", "lost"), ("won", "gave away"),
                                         ("received", "used"), ("gained", "spent"))):
            start = f"{who} started with {A} {noun}."
            for action, op in ((gain, "add"), (loss, "sub")):
                if action == "spent" and item != "dollar":
                    action = "handed out"
                change = f"{who} {action} {B} {noun}."
                story = _two_parts(start, change, reverse, k)
                yield f"{story} How many {noun} does {who} have now?", op, None


def _incomplete(domain):
    who, does, do, item, unit, prep = domain
    if unit in _TIMES:
        ask = ("How much did the supplies cost?", "How many helpers worked on this?",
               f"How many {item}s can {who} {do} on a tank of fuel?")
    else:
        ask = ("How long did that take?", f"How many {item}s per hour?",
               f"How much time does {who} need to {do} that many {item}s?")
    unrelated = ("Which day was this?", "Is that a good rate?", "Why is this interesting?")
    for reverse in (False, True):
        for k, fact in enumerate(_facts(domain, reverse)):
            yield f"{fact} {ask[k % 3]}", "missing", None
            yield fact if k % 2 else f"{fact} {unrelated[k % 3]}", "none", None
        for k, detail in enumerate(("desks", "lamps", "clocks", "shelves", "posters", "plants", "windows")):
            observed = f"{who} {does} {A} {item}s."
            story = _two_parts(observed, f"The office has {B} {detail}.", reverse, k)
            q = (f"How many {item}s can {who} {do} {prep} {X} {unit}s?",
                 f"How many {unit}s did that take?", f"How many {item}s per {unit}?")
            yield f"{story} {q[k % 3]}", "missing", None
            yield f"{story} What color are the {detail}?", "none", None


def _plan(pattern, op, target):
    slots = [key for _, key, _, _ in Formatter().parse(pattern) if key]
    assert 2 <= len(slots) == len(set(slots)) <= 3
    if op in ("missing", "none"):
        return op, -1, -1, -1, -1
    i = slots.index(target or "a")
    j = slots.index("x" if target else "b")
    if op in ("ratio", "mul", "add"):
        i, j = sorted((i, j))
    d = slots.index("b" if target == "a" else "a") if op == "ratio" else -1
    return op, i, j, d, slots.index(target) if target else -1


def lessons():
    """Yield (raw message, complete plan) pairs deterministically."""
    for k, domain in enumerate(_DOMAINS):
        who, _, _, item, _, _ = domain
        other = _DOMAINS[(k + 1) % len(_DOMAINS)][0]
        a, b, x = _VALUES[k % len(_VALUES)]
        for group in (_ratios(domain), _products(domain), _counts(who, other, item),
                      _incomplete(domain)):
            for pattern, op, target in group:
                yield pattern.format(a=a, b=b, x=x), _plan(pattern, op, target)
