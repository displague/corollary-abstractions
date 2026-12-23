"""Independent matched histories with both ordered quantities and person mentions fixed."""
from collections import Counter
import re

import system_cases as cases

INPUT = "65c3ee54b2d0a1bcdbe3202ee1b1a8ff8abd401ac13a8b79db90f476d2aed221"
LABELS = "4f45ca1ec5562aa0f3cc3bd7dc0ea24bc5676036ff92820b49f4f509bffc83c5"
SEALS = "2942e5c923bab9f01589281eba3b6a83fb0ae2c65dfb0ef44534cd7a0d796be1"


def validate(lines, keys):
    if len(lines) != 24 or len(keys) != len(lines):
        raise ValueError("Expected twelve matched pairs")
    for i in range(0, len(keys), 2):
        a, b = lines[i:i+2]
        left, right = keys[i:i+2]
        if (len(a) != 3 or len(b) != 3 or a[0] != b[0] or a[-1] != b[-1]
                or left["answer"] == right["answer"] or left["unit"] != right["unit"]
                or left["target"] != right["target"]):
            raise ValueError(f"Unmatched pair at {i+1}")
        owners = set(left["owners"])
        if len(owners) != 2 or set(right["owners"]) != owners:
            raise ValueError("Different people")

        def surface(row):
            return [w for w in re.findall(r"\d+|[^\W\d_]+", row[1].casefold())
                    if w in owners or w.isdecimal()]

        if surface(a) != surface(b) or not owners <= set(surface(a)):
            raise ValueError(f"Order changed at {i+1}")
        if any(left["owners"][who] == right["owners"][who] for who in owners):
            raise ValueError("Ownership must reverse")
        for text, k in zip((a, b), (left, right), strict=True):
            if (not k["why"].strip() or k["target"] not in owners
                    or k["target"] not in text[2].casefold()
                    or sorted(map(int, re.findall(r"\d+", text[1]))) != sorted(k["owners"].values())
                    or sorted(map(int, re.findall(r"\d+", text[0]))) != sorted([k["out"], k["per"]])
                    or min(k["out"], k["per"], *k["owners"].values()) <= 0
                    or k["answer"]*k["per"] != k["owners"][k["target"]]*k["out"]):
                raise ValueError(f"Inconsistent key at pair {i//2+1}")


def load():
    lines = cases.pinned(cases.HERE/"contrast_inputs.json", INPUT)
    keys = cases.pinned(cases.HERE/"contrast_keys.json", LABELS)
    validate(lines, keys)
    return lines, keys, cases.pinned(cases.HERE/"contrast_seals.json", SEALS)


def grade(values, keys):
    codes = "".join("u" if v is None else "c" if v == k["answer"] else "w"
                    for v, k in zip(values, keys, strict=True))
    pairs = Counter(codes[i:i+2] for i in range(0, len(codes), 2))
    return dict(codes=codes, **cases.counts(codes), pairs=pairs["cc"], by_pair=dict(pairs),
                changed_numbers=sum(a is not None and b is not None and a != b
                                    for a, b in zip(values[::2], values[1::2], strict=True)))


def score(replies, states, keys):
    numbers = []
    unit_hits = ""
    for messages, key in zip(replies, keys, strict=True):
        value = cases.numeric(messages[-1])
        numbers.append(value)
        unit_hits += "+" if (value == key["answer"] and
                             cases.result_unit(messages[-1]) == key["unit"].casefold()) else "-"
    return dict(numeric=grade(numbers, keys), number_and_unit=unit_hits.count("+"),
                pairs_with_unit=sum(unit_hits[i:i+2] == "++" for i in range(0, len(keys), 2)),
                unit_hits=unit_hits, seal=cases.suite.digest(list(zip(replies, states, strict=True))))
