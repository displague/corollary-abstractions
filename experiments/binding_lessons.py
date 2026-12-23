"""Synthetic training contrasts. No runtime rules, external data or test texts.

Before checking, expect 1,440 distinct digit-masked bodies, at least
150 stories with a repeated quantity in a request, all slot layouts
needed for three- and four-quantity MAWPS replacements and no token
overflow. A source-only deterministic choice should incur at least
1,440 errors on paired training rows, zero on matched repetitions.
"""
from itertools import combinations
from random import Random
import re


PEOPLE = ("Ada Amos Anton Ash Basil Brooke Cal Cy Dara Dena Eli Eva Finn Gus Hana Hugo Isla "
          "Jae Jules Kara Lin Mae Milo Nils Nora Omar Orla Pam Ravi Rex Rory Roy Sam Tia Uma Wes Zoe").split()
PRODUCTS = ("buttons pencils shells beads ribbons stamps magnets coins stickers bookmarks "
            "cards patches clips pins marbles tiles tokens crayons charms badges keychains").split()
COLORS = "red white black green blue yellow gold gray silver pink purple orange".split()
ACTIONS = (("paint", "painted"), ("wrap", "wrapped"), ("polish", "polished"),
           ("label", "labeled"), ("decorate", "decorated"), ("inspect", "inspected"),
           ("photograph", "photographed"), ("pack", "packed"))
GOODS = (("mugs", "plates"), ("socks", "scarves"), ("books", "posters"),
         ("rings", "bracelets"), ("vases", "bowls"), ("baskets", "mats"),
         ("tickets", "passes"), ("apples", "pears"), ("loaves", "cakes"))


def _list(parts):
    return ", ".join(parts[:-1])+", and "+parts[-1]


def _ask(rng, op, left, right):
    if op == 0:
        return rng.choice((f"How many for {left} and {right} combined?",
                           f"What's the total for {left} and {right}?",
                           f"Count just {right} and {left}. How many is that?",
                           f"Can you add up the counts for {right} and {left}?"))
    if op == 1:
        return rng.choice((f"How many more for {left} than for {right}?",
                           f"How far behind the count for {left} is the one for {right}?",
                           f"What's the difference between the counts for {right} and {left}?",
                           f"By how much does the count for {left} exceed the one for {right}?"))
    return rng.choice((f"How many times as many for {left} as for {right}?",
                       f"What's the ratio of the count for {left} to the count for {right}?",
                       f"By what factor is the count for {left} larger than the one for {right}?"))


def _counts(rng, op, values, targets, echo):
    n = len(values)
    subject = rng.choice(PEOPLE)
    item = rng.choice(PRODUCTS)
    pick = rng.choice
    verb, past = pick((("find", "found"), ("bring", "brought"), ("sell", "sold"),
                       ("make", "made"), ("collect", "collected"), ("receive", "received")))
    kind = rng.randrange(5)
    if kind == 0:
        names = rng.sample(PEOPLE, n)
        facts = [f"{who} {past} {v} {item}" for who, v in zip(names, values)]
        body = pick((". ".join(facts), _list(facts)))
        refs = names
    elif kind == 1:
        colors = rng.sample(COLORS, n)
        refs = [f"the {c} {item}" for c in colors]
        parts = [f"{v} {c} {item}" for c, v in zip(colors, values)]
        body = f"{subject} {past} "+_list(parts)
    elif kind == 2:
        refs = rng.sample(PRODUCTS, n)
        parts = [f"{v} {unit}" for unit, v in zip(refs, values)]
        body = f"{subject} {past} "+_list(parts)
    elif kind == 3:
        days = rng.sample("Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split(), n)
        refs = days
        parts = [f"{v} on {day}" for day, v in zip(days, values)]
        body = f"{subject} kept a log of {item}. The entries were "+_list(parts)
    else:
        actions = rng.sample(ACTIONS, n)
        parts = [f"{action} {v} {item}" for (_, action), v in zip(actions, values)]
        body = f"{subject} worked on separate batches. {subject} "+_list(parts)
        refs = [f"the {item} {subject} {a}" for _, a in actions]

    def ask(i, j):
        if echo:
            if op == 0:
                return f"What do I get if I add the count for {refs[j]} to the {values[i]}?"
            if op == 1:
                return f"How much less than {values[i]} was the count for {refs[j]}?"
            return f"How many times does the count for {refs[j]} fit into {values[i]}?"
        if kind == 0 and rng.randrange(2):
            a, b = names[i], names[j]
            if op == 0:
                return f"How many {item} did {a} and {b} {verb} together?"
            if op == 1:
                return f"How many fewer {item} did {b} {verb} than {a}?"
            return f"How many times as many {item} did {a} {verb} as {b}?"
        if kind == 4 and op == 0 and rng.randrange(2):
            return f"How many {item} did {subject} {actions[i][0]} or {actions[j][0]} in all?"
        return _ask(rng, op, refs[i], refs[j])

    return body+".", [ask(i, j) for i, j in targets]


def _grid(rng, op, values, targets):
    """Two subjects and two objects. Each name and object occurs twice."""
    people, items = rng.sample(PEOPLE, 2), rng.choice(GOODS)
    focus_person = rng.randrange(2)
    past = rng.choice(("counted", "bought", "ordered", "listed", "sold"))
    facts = [""]*4
    questions = []
    for k, (i, j) in enumerate(targets):
        a, b = rng.sample(range(2), 2)
        for slot, v in ((i, a), (j, b)):
            who, what = (k, v) if focus_person else (v, k)
            facts[slot] = f"{people[who]} {past} {values[slot]} {items[what]}"
        if focus_person:
            prefix, refs = f"Looking at what {people[k]} {past}, ", items
        else:
            prefix, refs = f"Counting only {items[k]}, ", people
        if op == 0:
            q = rng.choice(("what's the total?", "how many were there altogether?"))
        else:
            s = _ask(rng, op, refs[a], refs[b])
            q = s[0].lower()+s[1:]
        questions.append(prefix+q)
    return ". ".join(facts)+".", questions


def _product(rng, values, targets):
    """One common pack size or separate costs and orders for two different items."""
    questions = []
    if len(values) == 3:
        item = rng.choice(PRODUCTS)
        size, = set(targets[0]).intersection(targets[1])
        facts = [None]*3
        facts[size] = rng.choice((f"Each bag contains {values[size]} {item}",
                                  f"There are {values[size]} {item} in every bag"))
        for (i, j), name in zip(targets, rng.sample(PEOPLE, 2)):
            count = i if j == size else j
            facts[count] = f"{name} took {values[count]} bags"
            questions.append(rng.choice((f"How many {item} did {name} take?",
                                         f"How many {item} are in the bags {name} took?")))
    else:
        buyer = rng.choice(PEOPLE)
        facts = [None]*4
        for (i, j), item in zip(targets, rng.sample(PRODUCTS, 2)):
            price, count = rng.sample((i, j), 2)
            facts[price] = f"The {item} cost {values[price]} cents apiece"
            facts[count] = f"{buyer} bought {values[count]} {item}"
            questions.append(rng.choice((f"How many cents did {buyer} spend on {item}?",
                                         f"What did the {item} cost {buyer} in total, in cents?")))
    return ". ".join(facts)+".", questions


def _values(rng, n, op, targets):
    """Shuffle mention order after making the two directed calculations legal."""
    for _ in range(500):
        if op == 3:
            amounts = [rng.randint(2, 5)]
            for factor in rng.sample(range(2, 7), n-1):
                amounts.append(amounts[-1]*factor)
        else:
            amounts = rng.sample(range(2, 46), n)
        rng.shuffle(amounts)
        answers = set()
        for i, j in targets:
            a, b = amounts[i], amounts[j]
            if (op in (1, 3) and a < b) or (op == 3 and a % b):
                break
            answers.add((a+b, a-b, a*b, a//b)[op])
        if len(answers) == 2:
            return amounts
    raise ValueError("Cannot produce two distinct valid answers")


def pairs():
    """Adjacent scenes share arity and ordered labels for matched repetitions."""
    rng = Random(930178)
    seen = set()
    for op, count in enumerate((288, 216, 108, 108)):
        for k in range(count):
            n = 3+k%2
            if n == 4 and (op == 2 or k%4 == 1):
                a, b, c, d = rng.sample(range(n), n)
                targets = [(a, b), (c, d)]
            else:
                targets = rng.sample(list(combinations(range(n), 2)), 2)
            if op in (0, 2):
                targets = [tuple(sorted(t)) for t in targets]
            else:
                targets = [tuple(rng.sample(t, 2)) for t in targets]
            for _ in range(2):
                for _ in range(100):
                    values = _values(rng, n, op, targets)
                    if op == 2:
                        body, queries = _product(rng, values, targets)
                    elif k%4 == 1:
                        body, queries = _grid(rng, op, values, targets)
                    else:
                        body, queries = _counts(rng, op, values, targets, echo=k%6 == 0 or k%12 == 7)
                    masked = re.sub(r"\d+", "#", body.lower())
                    masked = tuple(re.findall(r"[a-z]+|#", masked))
                    if masked not in seen:
                        seen.add(masked)
                        break
                else:
                    raise ValueError("Cannot produce a distinct masked story")
                yield tuple((body, q, (op, i, j)) for q, (i, j) in zip(queries, targets))
