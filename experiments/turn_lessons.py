"""Counterfactual two-turn training examples. Never consulted at inference."""
from random import Random


def pairs(size=1600):
    """Two questions per scene. Adjacent scenes share the ordered labels."""
    if size % 20:
        raise ValueError("Expected a complete balanced block")
    rng = Random(52471)
    pick = rng.choice

    def nonce():
        return "".join(pick("bcdfghjklmnprstvwxyz")+pick("aeiou") for _ in range(4))+pick("fzkt")

    for i in range(size):
        kind, reverse = divmod(i//2 % 10, 2)
        a, b, unit, verb = rng.sample(sorted({nonce() for _ in range(8)}), 4)
        a, b = a.title(), b.title()
        unit = pick((unit+"s", unit+"s", "points", "badges", "crates", "kilograms", "pages"))
        past = pick((verb+"ed", "collected", "earned", "recorded", "received", "obtained"))
        small, factor = rng.sample(range(3, 18), 2)
        large = small*factor
        x, y = (small, large) if reverse else (large, small)
        high, low = (b, a) if reverse else (a, b)
        first, second = rng.sample((a, b), 2)
        if kind in (0, 1, 2):
            body = pick((f"{a} {past} {x} {unit} and {b} {past} {y} {unit}",
                         f"{a} {past} {x} {unit}. {b} {past} {y}",
                         f"The count for {a} is {x} {unit}, compared to {y} for {b}",
                         f"{a} has {x} {unit} while {b} has {y}",
                         f"I have two readings in {unit}. One is {x} for {a}, the other {y} for {b}"))
            total = pick((f"How many {unit} for {first} and {second} in all",
                          "What is the sum of their counts", "How many altogether",
                          "Can you give me their combined total", "How many between them",
                          f"Counting both {first} and {second}, how many {unit} are there",
                          "How much do the two figures add up to", "And the total"))
            gap = pick((f"How many more {unit} for {high} than {low}",
                        f"How many fewer {unit} for {low} than {high}",
                        f"By how much does {high} exceed {low}",
                        f"What's the difference between {high} and {low}, in {unit}",
                        f"How far behind {high} is {low}", f"How much is {high} ahead by"))
            ratio = pick((f"How many times as many {unit} for {high} as for {low}",
                          f"What is the ratio of {high} to {low}",
                          f"How many times does the count for {low} fit into that for {high}",
                          f"By what factor is {high} ahead of {low}"))
            questions = (((total, 0), (gap, 1+reverse)), ((total, 0), (ratio, 4+reverse)),
                         ((gap, 1+reverse), (ratio, 4+reverse)))[kind]
        elif kind == 3:
            body = pick((f"A rectangle measures {x} meters across and {y} meters deep",
                         f"Our field is {x} meters by {y} meters and rectangular",
                         f"I have a rectangular mat of length {x} meters and width {y} meters"))
            questions = ((pick(("What is its area", "How many square meters does it cover",
                                "How much space does it take up in square meters")), 3),
                         (pick(("What is the length plus the width", "How long are two adjoining edges together",
                                "How many meters along the front and down one side")), 0))
        else:
            body = pick((f"I have {x} red {unit} and {y} green {unit}",
                         f"I counted {x} {unit} in the morning and {y} in the afternoon",
                         f"There are {x} {unit} on one side and {y} on the other"))
            questions = ((pick((f"How many {unit} all told", "What's the overall count",
                                "How many would I have together", "How many is that in total")), 0),
                         (pick(("If I add the two counts, how many were damaged",
                                "How many did you have last year", "Can you tell how many were lost",
                                "I will be back later", "That is all for now", "I have a question")), 6))
        prefix = pick(("", "", "", "Actually, ", "I made a mistake. ", "Here are the numbers. "))
        if kind >= 3:
            prefix += f"At {a}, "
        ending = pick(("", ".", "."))
        end = pick(("?", "?", "", "."))
        yield tuple((prefix+body+ending, q+end, label) for q, label in questions)
