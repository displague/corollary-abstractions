"""ADR 0080. Post hoc numeric reachability for the default quantity specialist only."""
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json

from public_chat import cases, WEIGHTS, PINS, distribution
from quantity_literals import parse


def choices(values):
    current, extra = set(), set()
    for i, j in combinations(range(len(values)), 2):
        a, b = values[i], values[j]
        current.add(Fraction(a*b))
        current.update(Fraction(a*b, d) for k, d in enumerate(values) if k not in (i, j) and d)
        extra.update((a+b, a-b, b-a))
        if b:
            extra.add(Fraction(a, b))
        if a:
            extra.add(Fraction(b, a))
    return current, current | extra


def ceiling(rows):
    result = Counter()
    for text, gold in rows:
        result["items"] += 1
        tokens = parse(text)
        if not tokens or len(tokens.values) < 2:
            result["ineligible"] += 1
            continue
        old, new = choices(tokens.values)
        result["current"] += gold in old
        result["extended"] += gold in new
        result["additional"] += gold in new and gold not in old
    return dict(result)


def paired(first, second):
    """Only compare times for the very same questions answered correctly by both."""
    times = [[], []]
    wins = Counter(both=0, only_first=0, only_second=0)
    for task, (_, n, pin) in PINS.items():
        results = [report["tasks"][task] for report in (first, second)]
        for r in results:
            if (r["source"] != pin or len(r["outcomes"]) != n or len(r["elapsed_us"]) != n
                    or any(type(t) is not int or t < 0 for t in r["elapsed_us"])
                    or set(r["outcomes"]) - set("cwu") or r["outcomes"].count("c") != r["correct"]):
                raise ValueError("Incompatible measurement")
        for i, (a, b) in enumerate(zip(*(r["outcomes"] for r in results), strict=True)):
            if a == b == "c":
                wins["both"] += 1
                for t, r in zip(times, results, strict=True):
                    t.append(r["elapsed_us"][i]/1000)
            elif a == "c":
                wins["only_first"] += 1
            elif b == "c":
                wins["only_second"] += 1
    return dict(counts=dict(wins), shared_ms=list(map(distribution, times)))


if __name__ == "__main__":
    print("SVAMP", ceiling(cases("SVAMP")))
    reports = [json.loads((WEIGHTS/("public_"+name+".json")).read_bytes())
               for name in ("default", "participants", "qwen")]
    for a, b in combinations(reports, 2):
        print(a["mode"], b["mode"], paired(a, b))
