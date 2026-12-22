"""Independent aggregate scoring for single-step final-answer questions.

A proposed program and a committed answer are separate observations. A
reader may withhold a result after selecting a program. None for an entire
program column means there is no program evidence for this system.

Before testing, expect a fixed program per count sequence to complete no
pairs even if it gets individual answers right. An explicit unknown on a
control and an unparseable or absent reply have separate counters.
"""

from fractions import Fraction
import re

if __package__:
    from .operation_program import Program, Python
    from .public_chat import parse as parse_number
    from .quantity_literals import parse
else:
    from operation_program import Program, Python
    from public_chat import parse as parse_number
    from quantity_literals import parse


def _number(value):
    if value is None:
        return None
    if isinstance(value, str):
        if value.strip().casefold().removesuffix(".") in ("unknown", "underdetermined"):
            return None
        value = parse_number(value)
    if isinstance(value, Fraction):
        return value
    if type(value) in (int, float):
        return Fraction(str(value))
    raise ValueError("Expected a number, unknown or None")


def validate(cases, pairs):
    """Verify the partition, mention order and arithmetic without any predictions."""
    seen, solved = set(), {}
    for key, raw, program, answer in cases:
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("Missing or duplicate case key")
        seen.add(key)
        if program is None and answer is None:
            continue
        if program is None or type(answer) is not int or answer <= 0:
            raise ValueError(f"Invalid arithmetic label for {key}")
        text = parse(raw)
        digits = tuple(map(int, re.findall(r"[0-9]+", raw)))
        if text is None or text.values != digits:
            raise ValueError(f"Digit mentions changed for {key}")
        # Program enforces in-bounds, distinct indices and canonical +/* order.
        if Program.decode(program).execute(digits, Python) != answer:
            raise ValueError(f"Incorrect arithmetic for {key}")
        solved[key] = digits, answer
    paired = set()
    for left, right in pairs:
        if left == right or not {left, right} <= solved.keys() or {left, right} & paired:
            raise ValueError("Invalid or repeated pair member")
        a, x = solved[left]
        b, y = solved[right]
        if a != b or x == y:
            raise ValueError("Pairs require identical digit sequences and different answers")
        paired.update((left, right))
    if paired != solved.keys():
        raise ValueError("Unpaired arithmetic question")


def _numeric(rows, known):
    hits = set()
    scores = dict(total=0, answered=0, right=0, wrong=0, abstain=0, explicit_unknown=0,
                  proposed=0 if known else None)
    for key, gold, proposal, value in rows:
        target = _number(gold)
        if target is None:
            raise ValueError("Missing numeric target")
        scores["total"] += 1
        if proposal is not None:
            scores["proposed"] += 1
        guess = _number(value)
        if guess is None:
            scores["abstain"] += 1
            scores["explicit_unknown"] += value is not None
        else:
            scores["answered"] += 1
            if guess == target:
                hits.add(key)
            else:
                scores["wrong"] += 1
    scores["right"] = len(hits)
    return scores, hits


def public(rows, programs, values):
    """Score all public rows in order, including unsupported inputs. Return counts only."""
    choices = programs if programs is not None else [None]*len(rows)
    aligned = zip(rows, choices, values, strict=True)
    scored = ((i, gold, p, value) for i, ((_, gold), p, value) in enumerate(aligned))
    return _numeric(scored, programs is not None)[0]


def fresh(cases, pairs, programs, values):
    """Score labeled rows and their pairs. Controls never enter the accuracy denominator.

    operands requires both indices in order. unordered ignores order. reversed
    counts gold programs with descending indices. swapped counts proposals
    with the right operation but the opposite operand order.
    """
    validate(cases, pairs)
    keys = {k for k, *_ in cases}
    known = programs is not None
    if set(values) != keys or (known and set(programs) != keys):
        raise ValueError("Prediction keys must match the cases exactly")
    choices = {k: None for k in keys}
    if known:
        for key, proposal in programs.items():
            if proposal is not None:
                Program.decode(proposal)
                choices[key] = tuple(proposal)
    rows = ((k, gold, choices[k], values[k]) for k, _, _, gold in cases if gold is not None)
    scores, hits = _numeric(rows, known)
    scores.update(pairs=len(pairs), pair_numeric=sum(a in hits and b in hits for a, b in pairs),
                  reversed=0, controls=0, false_numbers=0, control_unknown=0, control_silent=0)
    metrics = ("op", "operands", "unordered", "swapped", "reversed_exact", "exact",
               "pair_exact", "control_proposed")
    scores.update(dict.fromkeys(metrics, 0 if known else None))
    exact = set()
    for key, _, target, _ in cases:
        choice = choices[key]
        if target is None:
            scores["controls"] += 1
            if choice is not None:
                scores["control_proposed"] += 1
            if _number(values[key]) is not None:
                scores["false_numbers"] += 1
            elif values[key] is None:
                scores["control_silent"] += 1
            else:
                scores["control_unknown"] += 1
            continue
        op, i, j = target
        scores["reversed"] += i > j
        if choice is None:
            continue
        scores["op"] += choice[0] == op
        scores["operands"] += choice[1:] == (i, j)
        scores["unordered"] += set(choice[1:]) == {i, j}
        scores["swapped"] += choice == (op, j, i)
        if choice == (op, i, j):
            exact.add(key)
            scores["reversed_exact"] += i > j
    if known:
        scores["exact"] = len(exact)
        scores["pair_exact"] = sum(a in exact and b in exact for a, b in pairs)
    return scores
