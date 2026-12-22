"""Synthetic training conversations with three requests about the same facts.

Predict 3,600 rows for the default seed. A reader ignoring the request can
choose at most one exact program per world. Even with a known operation it
will miss some requests because the people or items change the arguments.
This generator supplies annotations only. It never interprets incoming text.
"""

from random import Random


ADD, SUB, MUL, DIV = range(4)
SCENARIOS = 15
PEOPLE = ("Amara Ben Cal Daria Eli Farah Gwen Hector Iris Jules Kareem Lena "
          "Mei Noah Omar Petra Quinn Rafi Sara Tori Uma Victor Wen Xenia Yara Zane").split()
ITEMS = ("tiles shells buttons cards beads tokens pins marbles stickers magnets "
         "discs ribbons pebbles zimbles pelnits doviks grallums nebbins").split()


def _draft(rng, scenario):
    """Each fact has one literal. Annotate its index before shuffling the facts."""
    a, b, c, other = rng.sample(PEOPLE, 4)
    item, spare = rng.sample(ITEMS, 2)
    rate, n, k = rng.sample(range(3, 12), 3)
    total = rate * k
    x, y, z, w = rng.sample(range(3, 61), 4)
    if scenario == 0:
        facts = (f"{a} has {total} {item}.", f"{b} has {rate} {item}.")
        requests = (
            (f"How many {item} do {a} and {b} have together?", ADD, 0, 1, total + rate),
            (f"How many more {item} does {a} have than {b}?", SUB, 0, 1, total - rate),
            (f"{a} has how many times as many {item} as {b}?", DIV, 0, 1, k))
    elif scenario == 1:
        facts = (f"The bin labeled Oak belongs to {a} and holds {rate} {item}.",
                 f"The bin labeled Ash belongs to {b} and holds {total} {item}.")
        requests = (
            (f"What's the combined count in Oak and Ash?", ADD, 0, 1, rate + total),
            (f"How many {item} would {a} need to catch up with {b}?", SUB, 1, 0, total - rate),
            (f"How many groups the size of Oak's contents fit in Ash?", DIV, 1, 0, k))
    elif scenario == 2:
        facts = (f"{a} began with {total} {item}.", f"{b} started with {x} {item}.",
                 f"At lunch {a} gave {b} {n} {item}.")
        requests = (
            (f"How many {item} did {a} keep?", SUB, 0, 2, total - n),
            (f"After the gift, how many {item} did {b} have?", ADD, 1, 2, x + n),
            (f"How many {item} did {a} and {b} start with in all?", ADD, 0, 1, total + x))
    elif scenario == 3:
        facts = (f"{a} collected {total} {item}.", f"{b} collected {rate} more than {a}.",
                 f"{c} collected {n} fewer than {a}.")
        requests = (
            (f"How many {item} did {b} collect?", ADD, 0, 1, total + rate),
            (f"How many {item} did {c} collect?", SUB, 0, 2, total - n),
            (f"By how many {item} did {b} beat {c}?", ADD, 1, 2, rate + n))
    elif scenario == 4:
        facts = (f"{a} needs {total} {item} for a display.", f"{a} already has {rate} {item}.",
                 f"{b} offered to donate {x} {item}.")
        requests = (
            (f"Before accepting any donations, how many is {a} short?", SUB, 0, 1, total - rate),
            (f"If {a} accepts the offer, how many will {a} have?", ADD, 1, 2, rate + x),
            (f"How many groups of the size {a} already has would complete the display?", DIV, 0, 1, k))
    elif scenario == 5:
        facts = (f"{a} bought {n} packs of {item}.", f"Each pack contains {rate} {item}.",
                 f"{b} has {total} loose {item}.")
        requests = (
            (f"How many {item} did {a} buy?", MUL, 0, 1, n * rate),
            (f"How many full packs could {b} make with the loose {item}?", DIV, 2, 1, k),
            (f"If {b} fills just one pack, how many {item} will still be loose?", SUB, 2, 1, total - rate))
    elif scenario == 6:
        facts = (f"{a} finishes {rate} {item} an hour.", f"{a} works a shift of {n} hours.",
                 f"The order from {b} is for {total} {item}.")
        requests = (
            (f"How many {item} can {a} finish in a shift?", MUL, 0, 1, rate * n),
            (f"How many hours should {a} allow for the whole order?", DIV, 2, 0, k),
            ("How many will still be on order after the first hour?", SUB, 2, 0, total - rate))
    elif scenario == 7:
        facts = (f"The fair has {rate} teams.", f"{a} is sharing {total} {item} equally among the teams.",
                 f"{b} plans to bring another {n} {item} for each team.")
        requests = (
            (f"How many {item} does each team get from {a}?", DIV, 1, 0, k),
            (f"How many {item} will {b} bring in total?", MUL, 0, 2, n * rate),
            (f"If {a} first gives each team just one, how many will {a} have left?", SUB, 1, 0, total - rate))
    elif scenario == 8:
        facts = (f"{a} has a budget of {total} dollars.", f"Tickets cost {rate} dollars apiece.",
                 f"{b} wants {n} tickets.")
        requests = (
            (f"How many tickets can {a} afford?", DIV, 0, 1, k),
            (f"What will {b}'s tickets cost in dollars?", MUL, 1, 2, rate * n),
            (f"How much of the budget remains if {a} buys a single ticket?", SUB, 0, 1, total - rate))
    elif scenario == 9:
        facts = (f"{a} and {b} cycle at {rate} kilometers per hour.",
                 f"{b} rides for {n} hours.", f"{a}'s route is {total} kilometers long.")
        requests = (
            (f"How far does {b} travel in kilometers?", MUL, 0, 1, rate * n),
            (f"How many hours does {a}'s route take?", DIV, 2, 0, k),
            (f"After an hour, how many kilometers does {a} still have to ride?", SUB, 2, 0, total - rate))
    elif scenario == 10:
        facts = (f"A tray holds {rate} {item}.", f"{a} filled {n} trays.",
                 f"{b} filled {k} trays.")
        requests = (
            (f"How many {item} did {a} put in trays?", MUL, 0, 1, rate * n),
            (f"How many {item} did {b} put in trays?", MUL, 0, 2, rate * k),
            (f"How many trays did {a} and {b} fill altogether?", ADD, 1, 2, n + k))
    elif scenario == 11:
        facts = (f"{a} brought {total} {item}.", f"{b} brought {rate*n} {item}.",
                 f"A kit requires {rate} {item}.")
        high, low = (0, 1) if k > n else (1, 0)
        more, less = (a, b) if k > n else (b, a)
        requests = (
            (f"How many kits can {a} make alone?", DIV, 0, 2, k),
            (f"How many kits can {b} make alone?", DIV, 1, 2, n),
            (f"How many more {item} did {more} bring than {less}?", SUB, high, low, rate * abs(k - n)))
    elif scenario == 12:
        facts = (f"The goal for each club is {total} {item}.", f"{a}'s club has {n} {item}.",
                 f"{b}'s club has {rate} {item}.")
        requests = (
            (f"How many more {item} does {a}'s club need?", SUB, 0, 1, total - n),
            (f"How many more {item} does {b}'s club need?", SUB, 0, 2, total - rate),
            ("How many do the clubs have between them?", ADD, 1, 2, n + rate))
    elif scenario == 13:
        facts = (f"{a} owns {x} red {item}.", f"{a} owns {y} blue {item}.",
                 f"{b} owns {z} red {item}.", f"{b} owns {w} blue {item}.")
        high, low = (1, 3) if y > w else (3, 1)
        more, less = (a, b) if y > w else (b, a)
        requests = (
            (f"How many {item} does {a} own across both colors?", ADD, 0, 1, x + y),
            (f"How many red {item} do {a} and {b} own together?", ADD, 0, 2, x + z),
            (f"How many more blue {item} does {more} own than {less}?", SUB, high, low, abs(y - w)))
    else:
        facts = (f"{a} packed {n} boxes of {item}.", f"Each of {a}'s boxes holds {rate} {item}.",
                 f"{b} packed {k} boxes of {item}.", f"Each of {b}'s boxes holds {x} {item}.")
        requests = (
            (f"How many {item} did {a} pack?", MUL, 0, 1, n * rate),
            (f"How many {item} did {b} pack?", MUL, 2, 3, k * x),
            (f"How many boxes did {a} and {b} pack in all?", ADD, 0, 2, n + k))

    if len(facts) < 4 and rng.choice((True, False)):
        # Repeated magnitudes can name distinct mentions. Keep addresses by clause.
        amount = rng.choice((rate, x, y))
        facts += (rng.choice((f"{other} has {amount} {spare}.",
                              f"Nearby, {other} sorted {amount} {spare}.",
                              f"{other} counted {amount} {item} at a different site.")),)
    return facts, requests


def worlds(seed=91, count=1200):
    """Yield (facts, ((question, (op, i, j), answer), ...)) with zero-based mentions."""
    if type(count) is not int or count < 0:
        raise ValueError("count must be a nonnegative integer")
    rng = Random(seed)
    for start in range(0, count, SCENARIOS):
        for scenario in rng.sample(range(SCENARIOS), min(SCENARIOS, count - start)):
            while True:
                facts, requests = _draft(rng, scenario)
                if len({answer for *_, answer in requests}) == len(requests):
                    break
            order = rng.sample(range(len(facts)), len(facts))
            rows = []
            for question, op, a, b, answer in requests:
                i, j = order.index(a), order.index(b)
                if op in (ADD, MUL) and i > j:
                    i, j = j, i
                rows.append((question, (op, i, j), answer))
            rng.shuffle(rows)
            yield " ".join(facts[i] for i in order), tuple(rows)
