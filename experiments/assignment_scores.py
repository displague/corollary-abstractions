"""Held-out assignment scoring. Keep the quantity and ownership labels in the parent."""
from fractions import Fraction
from hashlib import sha256
import re

import contrast_scores as contrast
import deferred_scores as rates
from external_rates import NUMBERS
import revision_scores as revision
import system_cases as cases

INPUT = "1a3cb19e137a870bc1246cb108d436512b707ac41d4ae82ca9b3f2b9918471c7"
LABELS = "f75daf817c4763a5828e3ce6b218ec6dbb86486f3768b0e621a62bc76e7b5369"
SEALS = "78bca1b06ea33244533dbfdef56f036ce3608f7cec3ad2dd238512e46178fd6a"
FREEZE = "d120889f114deb0097a32ddb7e8e5d88b4cf86fbe37e3d6801fb842fa37d19bf"


def frozen():
    names = ("assignment_worker.py", "assignment_reader.py", "assignment_fit.py",
             "assignment_lessons.json", "assignment_uncertain.json", "results/assignment_fit.json")
    return cases.suite.digest([revision.frozen(), *[
        sha256((cases.HERE/name).read_text(encoding="utf8").encode()).hexdigest() for name in names]])


def validate(lines, keys, *, unknowns=8):
    if len(lines) != 24 + unknowns or len(keys) != len(lines) or any(len(row) != 3 for row in lines):
        raise ValueError("Incomplete assignment histories")
    contrast.validate(lines[:24], keys[:24])
    for i, (row, key) in enumerate(zip(lines, keys, strict=True)):
        if (not key["source"] or not key["unit"] or key["source"] == key["unit"] or not key["why"].strip()
                or key["target"] not in row[-1].casefold() or key["source"] not in row[1].casefold()
                or sorted(map(int, re.findall(r"\d+", row[0]))) != sorted([key["out"], key["per"]])
                or len(set(re.findall(r"\d+", row[1]))) != 2
                or min(key["out"], key["per"]) <= 0):
            raise ValueError(f"Inconsistent rate or question at {i+1}")
        if i >= 24 and (key["owners"] or key["answer"] is not None):
            raise ValueError("Unknown must have no assignments")
        if i < 24 and (type(key["answer"]) is not int or key["answer"] <= 0):
            raise ValueError("Missing result")


def load():
    if frozen() != FREEZE:
        raise ValueError("Assignment reader or training material changed")
    lines = cases.pinned(cases.HERE/"assignment_inputs.json", INPUT)
    keys = cases.pinned(cases.HERE/"assignment_keys.json", LABELS)
    validate(lines, keys)
    return lines, keys, cases.pinned(cases.HERE/"assignment_seals.json", SEALS)


def result_pair(text):
    """Allow compound units within the full reply format, only for this study."""
    match = re.fullmatch(rf"I get ({cases.public.NUMBER}) ([^\W\d_]+(?: [^\W\d_]+)+) "
                         r"from \d+ × \d+(?: ÷ \d+)?\.", text)
    if match:
        return cases.public.parse(match[1]), match[2].casefold()
    return cases.numeric(text), cases.result_unit(text)


def premise(lines, turn, value, unit):
    """Independent literal address and character span from the writer's sentence."""
    text = lines[turn-1]
    # The address ordinal includes number words, even when the gold quantity is a digit.
    matches = []
    position = 0
    for index, m in enumerate(re.finditer(r"\d+|[^\W\d_]+|[?]", text)):
        word = m[0].casefold()
        if word.isdecimal() or word in NUMBERS:
            position += 1
        if (word.isdecimal() and int(word) == value
                and re.match(rf"\s+{re.escape(unit)}\b", text[m.end():].casefold())):
            matches.append((turn, position, m.span(), value, unit, index+1))
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous source premise")
    return matches[0]


def address(q):
    return q[0], q[1], tuple(q[2]), q[3], q[4], q[5]


def score(lines, replies, states, keys):
    values, units = zip(*(result_pair(row[-1]) for row in replies), strict=True)
    hits = "".join("+" if v == key["answer"] and unit == key["unit"] else "-"
                   for v, unit, key in zip(values[:24], units[:24], keys[:24], strict=True))
    result = dict(numeric=contrast.grade(values[:24], keys[:24]), unit_hits=hits,
                  number_and_unit=hits.count("+"),
                  pairs_with_unit=sum(hits[i:i+2] == "++" for i in range(0, 24, 2)))
    codes = "".join("!" if value is not None else "d" if cases.unparsed_number(row[-1]) else "."
                    for value, row in zip(values[24:], replies[24:], strict=True))
    bad_links, claims, wrong_owner = [], [], []
    verified, incorrect_sources = [], []
    wrong = correct = unsupported = 0
    unsupported_histories = []
    for i, (messages, trace, key) in enumerate(zip(lines, states, keys, strict=True), 1):
        output = premise(messages, 1, key["out"], key["unit"])
        divisor = premise(messages, 1, key["per"], key["source"])
        expected = {(who, premise(messages, 2, n, key["source"])) for who, n in key["owners"].items()}
        observed = set()
        for state in trace:
            frame = rates.current(state)
            if frame:
                observed.update((rates.owner(who), address(q)) for who, q in frame["amounts"])
        # A link carried through several turns counts once, even if it is later retracted.
        correct += len(observed & expected)
        wrong += len(observed - expected)
        if observed - expected:
            bad_links.append(i)
        if not expected:
            unsupported += len(observed)
            if observed:
                unsupported_histories.append(i)
        frame = rates.current(trace[-1])
        if frame and frame["claim"]:
            claims.append(i)
            owner, value = frame["claim"]
            if rates.owner(owner) != key["target"]:
                wrong_owner.append(i)
            if Fraction(value) != values[i-1]:
                raise ValueError("Claim does not match response")
            if "proof" in frame:
                amount = next((q for who, q in expected if who == key["target"]), None)
                live = dict(frame["amounts"]).get(owner)
                if (amount is None or live is None or address(live) != amount or not frame["rates"]
                        or set(map(address, frame["rates"][-1])) != {output, divisor}
                        or frame["proof"] != [list(p[:2]) for p in (amount, output, divisor)]):
                    incorrect_sources.append(i)
                elif i not in wrong_owner and hits[i-1] == "+":
                    verified.append(i)
    result.update(unknown=codes, extra=codes.count("!"), unknown_unparsed_digits=codes.count("d"),
                  bad_write_histories=bad_links, claims=claims, wrong_owner=wrong_owner,
                  verified=verified, incorrect_sources=incorrect_sources, correct_links=correct,
                  wrong_links=wrong, unsupported_links=unsupported,
                  unsupported_histories=unsupported_histories,
                  questions=sum(t.rstrip().endswith("?") for row in replies for t in row),
                  premature=sum(result_pair(t)[0] is not None for row in replies for t in row[:-1]),
                  seal=cases.suite.digest(list(zip(replies, states, strict=True))))
    return result
