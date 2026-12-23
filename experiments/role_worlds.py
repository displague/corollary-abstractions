"""Generate labelled training questions. No incoming chat is parsed here.

Before checking the default seed, predict 900 scenes, 3,600 rows, 600 missing
operands, 600 negative answers and no conflicting labels after masking values.
Each scene has four different labels. Even an oracle that only sees the facts
can therefore get at most one program per scene. In the signed scenes even
a bag of question words cannot distinguish the two opposite requests.

This is training material. Performance on these templates measures neither
generalization to independent writers nor understanding of ordinary chat.
"""

from random import Random

ADD, SUB, MUL, DIV = range(4)
SIGNED = 12
FAMILIES = 18
PEOPLE = ("Adel Beck Cora Dilan Emre Faye Gil Hana Imani Jess Kai Luisa "
          "Mira Nico Ona Pavi Rae Sal Tessa Uli Val Wes Yumi Zane").split()
PLACES = ("Brookside Crestwood Dunton Eastgate Firgrove Glendale Highfield "
          "Lakeview Northport Parkside Ridgeway Silverton Westhaven").split()
DAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()
ITEMS = ("envelopes", "pins", "pencils", "paint brushes", "ribbons", "red beads",
         "bookmarks", "tickets", "shells", "postcards", "trading cards",
         "stickers", "glass marbles", "puzzle pieces", "brass buttons")


def _signed(rng, family):
    """Give two readings contrasting the same two facts, plus a matched omission.

    A fact names a single referent. The third referent may appear as another
    observation. The fourth is never observed. Each question's slots are
    filled from this same list, independent of the order used for the facts.
    """
    who, bystander = rng.sample(PEOPLE, 2)
    unit, spare = rng.sample(ITEMS, 2)
    domain = [p for p in PEOPLE if p not in (who, bystander)]
    reverse = False
    if family == 0:
        fact = f"{{x}} owns {{n}} {unit}."
        contrast = f"How many more {unit} does {{a}} own than {{b}}, counting a deficit as negative?"
        together = f"How many {unit} do {{a}} and {{b}} own in total?"
    elif family == 1:
        domain = PLACES
        fact = f"At {{x}}, the shop sold {{n}} {unit}."
        contrast = "What do you get when you subtract sales at {a} from sales at {b}?"
        reverse = True
        together = f"Between {{a}} and {{b}}, how many {unit} did the shops sell?"
    elif family == 2:
        domain = DAYS
        fact = f"{who} sorted {{n}} {unit} on {{x}}."
        contrast = "If I deduct the count for {b} from the count for {a}, what's left?"
        together = f"How many {unit} did {who} sort on {{a}} and {{b}} combined?"
    elif family == 3:
        domain = [u for u in ITEMS if u not in (unit, spare)]
        fact = f"{who}'s collection includes {{n}} {{x}}."
        contrast = "What's the number of {a} minus the number of {b}?"
        together = f"Counting only {{a}} and {{b}}, how many items does {who} have?"
    elif family == 4:
        fact = "The score for {x} was {n} points."
        contrast = "How far behind {a} was {b} in points, taking a lead as negative?"
        together = "What was the combined score for {a} and {b}?"
    elif family == 5:
        fact = "It took {x} exactly {n} minutes to finish the course."
        contrast = "By how many minutes did {a} beat {b}, with a loss negative?"
        reverse = True
        together = "What was the sum of the finishing times for {a} and {b} in minutes?"
    elif family == 6:
        domain = PLACES
        fact = "The gauge in {x} reads {n} degrees."
        contrast = "What is the change in temperature going from {a} to {b}?"
        reverse = True
        together = "What is the sum of the gauge readings in {a} and {b}?"
    elif family == 7:
        domain = PLACES
        fact = "{x} lies at mile marker {n} along the trail."
        contrast = "Going from {a} to {b}, what is the signed change in mile markers?"
        reverse = True
        together = "If I add the marker numbers for {a} and {b}, what do I get?"
    elif family == 8:
        domain = DAYS
        fact = f"On {{x}}, {who} spent {{n}} dollars on supplies."
        contrast = "By how many dollars was spending on {a} above spending on {b}, negative if below?"
        together = f"How much money did {who} spend across {{a}} and {{b}}?"
    elif family == 9:
        domain = PLACES
        fact = f"There are {{n}} {unit} at the {{x}} counter."
        contrast = "What remains if the quantity at {a} is taken away from the quantity at {b}?"
        reverse = True
        together = f"What is the total number of {unit} at {{a}} and {{b}}?"
    elif family == 10:
        fact = f"To {{x}}, {who} sent {{n}} {unit}."
        contrast = f"How many fewer {unit} did {{a}} receive than {{b}}, negative if more?"
        reverse = True
        together = f"How many {unit} were sent to {{a}} and {{b}} altogether?"
    else:
        fact = "{n} laps were completed by {x}."
        contrast = "What was the signed margin of {a} over {b} in laps?"
        together = "How many laps were completed by {a} and {b} together?"

    labels = rng.sample(domain, 4)
    x, y, z = rng.sample(range(2, 97), 3)
    facts = [fact.format(x=label, n=n) for label, n in zip(labels[:3], (x, y, z), strict=True)]
    if not rng.randrange(2):
        facts.pop()
    if rng.randrange(2):
        # An identical numeral can name another quantity entirely.
        facts.append(f"Meanwhile, {bystander} bought {rng.choice((x, y, z))} {spare}.")
    questions = []
    for i, j in ((0, 1), (1, 0)):
        q = contrast.format(a=labels[i], b=labels[j])
        left, right = (j, i) if reverse else (i, j)
        questions.append((q, (SUB, left, right)))
    a, b = rng.sample(labels[:2], 2)
    questions.append((together.format(a=a, b=b), (ADD, 0, 1)))
    if rng.randrange(2):
        a = labels[3]
    else:
        b = labels[3]
    questions.append((rng.choice((contrast, together)).format(a=a, b=b), None))
    return facts, questions


def _groups(rng, family):
    """Two independent groups. Every quantity is known, even across topics."""
    a, b = rng.sample(PEOPLE, 2)
    unit = rng.choice(ITEMS)
    x, y, factor, k = rng.sample(range(2, 12), 4)
    z = x * factor
    if family == 12:
        facts = (f"{a} filled {x} cartons.", f"Each of {a}'s cartons contains {y} {unit}.",
                 f"{b} filled {z} cartons.", f"Each of {b}'s cartons contains {k} {unit}.")
        pair = [f"How many {unit} did {who} pack?" for who in (a, b)]
        total = f"How many cartons did {a} and {b} fill in all?"
        ratio = f"How many times as many cartons did {b} fill as {a}?"
    elif family == 13:
        a, b = rng.sample(PLACES, 2)
        facts = (f"The lot at {a} is {x} meters wide.", f"The lot at {a} is {y} meters long.",
                 f"The lot at {b} is {z} meters wide.", f"The lot at {b} is {k} meters long.")
        pair = [f"What is the area in square meters of the rectangular lot at {p}?" for p in (a, b)]
        total = f"How many meters do the widths of the lots at {b} and {a} add up to?"
        ratio = f"How many times as wide as the lot at {a} is the lot at {b}?"
    elif family == 14:
        a, b = rng.sample(DAYS, 2)
        facts = (f"The machine ran for {x} hours on {a}.", f"On {a} the machine made {y} {unit} per hour.",
                 f"On {b} the machine ran for {z} hours.", f"The machine made {k} {unit} an hour on {b}.")
        pair = [f"On {day}, how many {unit} did the machine make?" for day in (a, b)]
        total = f"How many hours did it run on {a} and {b} altogether?"
        ratio = f"How many times as long did the machine run on {b} as on {a}?"
    else:
        # Fix integer quotients at generation. The model never sees magnitudes.
        x, z = x * y * k, z * y * k
        if family == 15:
            facts = (f"{a} has {x} {unit}.", f"{a} packs {y} {unit} per pouch.",
                     f"{b} has {z} {unit}.", f"{b} packs {k} {unit} per pouch.")
            pair = [f"How many pouches can {who} fill using all their {unit}?" for who in (a, b)]
            total = f"How many {unit} do {a} and {b} have between them?"
            ratio = f"How many times as many {unit} does {b} have as {a}?"
        elif family == 16:
            a, b = rng.sample(PLACES, 2)
            facts = (f"{x} {unit} were delivered to {a}.", f"{a} has {y} classes.",
                     f"{z} {unit} were delivered to {b}.", f"{b} has {k} classes.")
            pair = [f"If the classes at {p} share its {unit} equally, how many does each class get?"
                    for p in (a, b)]
            total = f"What is the combined number of {unit} delivered to {b} and {a}?"
            ratio = f"How many times the delivery to {a} was the delivery to {b}?"
        else:
            facts = (f"{a} cycled {x} meters.", f"The ride took {a} exactly {y} minutes.",
                     f"{z} meters were covered by {b} on a bike.", f"{b}'s ride lasted {k} minutes.")
            pair = [f"How many meters per minute did {who} average?" for who in (a, b)]
            total = f"How far did {a} and {b} cycle altogether in meters?"
            ratio = f"How many times as far as {a} did {b} cycle?"
    op = MUL if family < 15 else DIV
    return facts, [(pair[0], (op, 0, 1)), (pair[1], (op, 2, 3)),
                   (total, (ADD, 0, 2)), (ratio, (DIV, 2, 0))]


def rows(seed=1223, count=900):
    """Return a list of (raw text, program or None), four rows per scene.

    Shuffle facts after labelling their source clauses, then translate each
    operand independently to a literal index. Do not infer roles from values.
    """
    if type(count) is not int or count < 0:
        raise ValueError("count must be a nonnegative integer")
    rng = Random(seed)
    result = []
    for start in range(0, count, FAMILIES):
        for family in rng.sample(range(FAMILIES), min(FAMILIES, count-start)):
            facts, questions = (_signed if family < SIGNED else _groups)(rng, family)
            order = rng.sample(range(len(facts)), len(facts))
            clauses = [facts[i] for i in order]
            if rng.randrange(3) == 0:
                clauses.insert(rng.randrange(len(clauses)+1), rng.choice((
                    "It looks like rain.", "A bell rang outside.", "The dog went back to sleep.")))
            body = " ".join(clauses)
            rng.shuffle(questions)
            for question, program in questions:
                if program is not None:
                    op, left, right = program
                    i, j = order.index(left), order.index(right)
                    if op in (ADD, MUL) and i > j:
                        i, j = j, i
                    program = (op, i, j)
                result.append((body + " " + question, program))
    return result
