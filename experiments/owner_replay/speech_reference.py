"""Capture scripts without labels or answer-key access."""
from experiments.owner_choice import learn
from . import live, repair_trial


INPUTS = "0331e57133da2e9bcf06201407c74358d93d8544ede6fdd5dfc9fa79973a1183"


def rows():
    cases = live.read("speech_blind.json", INPUTS)
    if [r["id"] for r in cases] != list(range(1, 33)):
        raise ValueError("Expected 32 cases")
    for case in cases:
        a, b = case["statements"]
        q = case["question"]
        if (set(case) != {"id", "statements", "question"} or a == b
                or repair_trial.amount(a) != repair_trial.amount(b)
                or any(t.isdecimal() for t in learn.tokenize(q))
                or any(not 0 < len(learn.tokenize(s)) < learn.WIDTH for s in (a, b, q))):
            raise ValueError("Invalid statement comparison")
    return cases


def schedule():
    result = [(s, r["question"]) for r in rows() for s in r["statements"]]
    if len(set(result)) != 64:
        raise ValueError("Duplicated prompts")
    return result
