"""Synthetic current-turn requests for training. No task keys or runtime matching.

Before checking, expect 1,440 contrasts, at least 400 without digits,
at least 400 exact word-bag swaps and no message reaching 96 tokens.
Terminal punctuation and literal positions alone must force at least
one error per pair. A requested number need not be computable.
"""
from random import Random


KINDS = ("fact", "indirect", "verification", "report", "attribution", "quote",
         "assignment", "negation", "correction", "retraction", "conditional", "missing")
PEOPLE = ("Ana Bo Carla Dean Eli Fay Gail Han Ian Jane Kai Leo Maya Nia Owen Pia "
          "Quin Reed Sita Tom Uma Val Will Yara Zoe").split()
ITEMS = ("buttons pencils stickers plates books beads shells pins magnets tiles "
         "baskets candles tickets shirts coasters notebooks cups postcards").split()


def _item(rng):
    if rng.randrange(2):
        return rng.choice(ITEMS)
    return "".join(rng.choice("bcdfghklmnprstvz")+rng.choice("aeiou") for _ in range(3))+"ts"


def _frame(i, rng, a, b, item):
    """Facts, imperative, direct question, embedded question and yes/no check."""
    n, m = sorted(rng.sample(range(2, 26), 2), reverse=True)
    if i == 0:
        return (f"{a} packed {n} {item} and {b} packed {m} {item}",
                f"add up the {item} that {a} and {b} packed",
                f"How many {item} did they pack in all",
                f"how many {item} they packed altogether",
                f"Did both of them pack {item}")
    if i == 1:
        return (f"{a} has {n} {item} and {b} has {m} {item}",
                f"find the difference between the counts of {item}",
                f"How many more {item} does {a} have than {b}",
                f"how many more {item} {a} has than {b}",
                f"Does {a} have more {item} than {b}")
    if i == 2:
        return (f"{a} packed {n} bags with {m} {item} each",
                f"count all the {item} in the bags",
                f"How many {item} did {a} pack",
                f"how many {item} {a} packed",
                f"Did {a} pack the same number of {item} in each bag")
    if i == 3:
        return (f"{a} split {n*m} {item} equally among {m} teams",
                f"work out the number of {item} per team",
                f"How many {item} went to each team",
                f"how many {item} each team received",
                f"Did the teams get equal numbers of {item}")
    if i == 4:
        return (f"{a} sorted {n*m} {item} in {m} hours",
                f"calculate the average number of {item} sorted per hour",
                f"On average, how many {item} did {a} sort per hour",
                f"how many {item} {a} sorted per hour on average",
                f"Did {a} spend more than an hour sorting {item}")
    return (f"{a} bought {n} {item} for {m} cents each",
            f"calculate the total cost of the {item} in cents",
            f"How many cents did {a} spend in all",
            f"how much {a} spent on {item} in cents",
            f"Was the price the same for all the {item}")


def _contrast(kind, rng, frame, name, item, include):
    fact, task, question, embedded, check = frame
    prefix = fact+". " if include else ""
    other = rng.choice((f"describe the {item}", f"explain what the {item} are for",
                        f"identify the person who made the {item}", f"describe the shape of the {item}"))
    request = rng.choice((f"Please {task}", f"Tell me {embedded}", f"I need to know {embedded}"))
    period = rng.choice((".", ".", ""))
    mark = rng.choice(("?", "?", ""))

    if kind == "fact":
        return fact+". "+request, fact, period
    if kind == "indirect":
        yes, no = rng.choice((("I'd like to know", "I already know"),
                              ("I need you to tell me", "I remember you telling me"),
                              ("I'm trying to find out", "I just found out")))
        return prefix+yes+" "+embedded, prefix+no+" "+embedded, period
    if kind == "verification":
        return prefix+question, prefix+check, mark
    if kind == "report":
        return prefix+request, prefix+f"{name} asked me to {task}", period
    if kind == "attribution":
        return (prefix+f"Use {name}'s notes to {task}",
                prefix+f"I used {name}'s notes to {task}", period)
    # Put the live request first as often as last in competing clauses.
    current_first = rng.randrange(2)
    if kind == "quote":
        aside = rng.choice((f"Where are the {item}", f"Who made the {item}", f"What color are the {item}"))

        def ask(old, current):
            if current_first:
                return prefix+f'My question is, "{current}?" {name} asked, "{old}?"'
            return prefix+f'{name} asked, "{old}?" My question is, "{current}?"'

        return ask(aside, question), ask(question, aside), ""
    if kind == "assignment":
        def assign(mine, yours):
            if current_first:
                return prefix+f"Could you {yours}? I'll {mine}"+period
            return prefix+f"I'll {mine}. Could you {yours}"+mark

        return assign(other, task), assign(task, other), ""
    if kind == "negation":
        def exclude(skip, do):
            if current_first:
                return prefix+f"Please {do}. Don't {skip}"
            return prefix+f"Don't {skip}. Please {do}"

        return exclude(other, task), exclude(task, other), period
    if kind == "correction":
        prefix = rng.choice(("Correction. ", "I had that wrong. ", "Replace my earlier figures. "))+fact
        return prefix+". "+request, prefix, period
    if kind == "retraction":
        def revise(old, new):
            if current_first:
                return prefix+f"Please {new} instead. I take back my request to {old}"
            return prefix+f"I take back my request to {old}. Please {new} instead"

        return revise(other, task), revise(task, other), period
    if kind == "conditional":
        prefix = rng.choice(("Suppose ", "Imagine ", "Let's say "))+fact+". "
        return prefix+question, prefix+check, mark
    if kind == "missing":
        n = rng.randint(2, 90)
        gap, ask, verify = rng.choice((
            (f"{name} bought {n} {item}. I don't have the price",
             f"What did the {item} cost in total",
             f"Do we have enough information to calculate the cost of the {item}"),
            (f"{name} filled {n} bags with {item}. I forgot the number in each bag",
             f"How many {item} are in the bags in all",
             f"Is the number of bags enough to work out how many {item} there are"),
            (f"{name} packed {n} {item} and I packed some too",
             f"What's the total number of {item} we packed together",
             "Is my count missing from those figures")))
        return gap+". "+ask, gap+". "+verify, mark
    raise ValueError("Unknown lesson")


def lessons(size=1440):
    """Yield (kind, numerical request, other turn). Facts and digits never distinguish the labels."""
    rng = Random(72819)
    for i in range(size):
        cycle, index = divmod(i, len(KINDS))
        kind = KINDS[index]
        a, b, name = rng.sample(PEOPLE, 3)
        item = _item(rng)
        frame = _frame(cycle % 6, rng, a, b, item)
        yes, no, end = _contrast(kind, rng, frame, name, item, cycle//6 % 2 == 0)
        yield kind, yes+end, no+end
