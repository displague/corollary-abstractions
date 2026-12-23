"""Blind two-turn scripts. No branches, speaker labels or addresses enter Chat."""
from experiments.owner_choice import learn
from . import live, repair_trial


INPUTS = "d8a131e44b22c492056a17b8c410757c9601a45cdf05dac83866cb6b962f1820"


def rows(filename="lexical_blind.json", pin=INPUTS):
    cases = live.read(filename, pin)
    if [r["id"] for r in cases] != list(range(1, 17)):
        raise ValueError("Expected 16 shuffled quartets")
    for r in cases:
        lines = r["statements"]
        q = r["question"]
        if (set(r) != {"id", "statements", "question"}
                or len(lines) != 4 or len(set(lines)) != 4
                or len({repair_trial.amount(s) for s in lines}) != 1
                or any(t.isdecimal() for t in learn.tokenize(q))
                or any(not 0 < len(learn.tokenize(s)) < learn.WIDTH for s in (*lines, q))):
            raise ValueError("Invalid quartet")
    return cases


def schedule(cases=None):
    scripts = [(s, r["question"]) for r in (rows() if cases is None else cases) for s in r["statements"]]
    if len(set(scripts)) != 64:
        raise ValueError("Repeated script")
    return scripts
