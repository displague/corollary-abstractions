"""Reference grades for the open lesson diagnostic. No interpreter in this module."""
from collections import Counter, defaultdict
from fractions import Fraction
import re

import lesson_evidence as evidence
import system_cases as cases

ENDINGS = "20b786a9f3b231173716bc7e9b68edfaaee28bed67c67fdd459126b62dfd234a"


def judgments():
    data = cases.pinned(evidence.ROOT/"endings.json", ENDINGS)
    return {tuple(ending): row for ending, row in data}


def evaluate(keys, values):
    """Row is (number, unit, inferred amount, question, missing-meaning, explanation)."""
    by_world = defaultdict(list)
    decisions = []
    for key, (number, unit, quantity, question, missing, support) in zip(keys, values, strict=True):
        wanted = key["answer"]
        code = (("u" if number is None else "x") if wanted is None else
                "a" if number is None else "c" if number == wanted else "w")
        exact = code == "c" and unit == key["unit"]
        amount = quantity is not None and quantity == key["amount"]
        decision = (exact and amount) or (code == "u" and quantity is None)
        row = dict(code=code, quantity=amount, exact=exact, right=decision,
                   question=question, missing=missing and code == "u", support=support and exact)
        decisions.append(row)
        by_world[(key["writer"], key["index"])].append((key, row))
    if len(by_world) != 8 or any(len(rows) != 24 for rows in by_world.values()):
        raise ValueError("Incomplete group")

    def totals(rows):
        codes = "".join(r["code"] for r in rows)
        return dict(n=len(rows), correct=codes.count("c"), wrong=codes.count("w"),
                    unscored=codes.count("a"), unresolved_withheld=codes.count("u"),
                    extra=codes.count("x"), **{name: sum(int(r[name]) for r in rows)
                    for name in ("exact", "quantity", "right", "question", "missing", "support")})

    result = dict(codes="".join(row["code"] for row in decisions), all=totals(decisions))
    for writer in "ab":
        groups = [rows for (w, _), rows in sorted(by_world.items()) if w == writer]
        rows = [r for g in groups for _, r in g]
        result[writer] = dict(**totals(rows), complete=sum(all(r["right"] for _, r in g) for g in groups),
            changed=sum(all(r["right"] for k, r in g if not k["direct"] and k["condition"] >= 2)
                        for g in groups),
            preservation=sum(all(r["right"] for k, r in g if k["direct"]) for g in groups))
    for kind, bit in (("direct", True), ("alias", False)):
        result[kind] = totals([r for k, r in zip(keys, decisions, strict=True) if k["direct"] == bit])
    return result

def chat(keys, replies, observed):
    judge = judgments()
    values = []
    endings = []
    events = Counter()
    active = Counter()
    written = Counter()
    for k, row, record in zip(keys, replies, observed, strict=True):
        pair = tuple(row[-2:])
        number, unit, question, missing, support = judge[pair]
        # The amount a numerical answer implies under the registered rate.
        # This earns no credit for a real observation or a derivation.
        quantity = None if number is None else Fraction(number*k["divisor"], k["output"])
        values.append((number, unit, quantity, question, missing, support))
        endings.append(list(judge).index(pair))
        before = record["reset"]["after"]
        for turn in record["turns"]:
            for event in turn["events"]:
                events[event["kind"]] += 1
                if event["kind"] == "lesson" and event["accepted"]:
                    active["accepted_turns"] += 1
            state = turn["state"]
            for name, field in (("frame", "observations"), ("frame", "proof"),
                                ("vocabulary", "entries"), ("instances", "facts"),
                                ("relations", "inventory"), ("concepts", "records"),
                                ("candidate", "link")):
                part = state[name] or {}
                if part.get(field) and part[field] != (before[name] or {}).get(field):
                    written[name+"."+field] += 1
            before = state
    if any(v[-1] or v[-2] for v in values):
        raise ValueError("New explanation or clarification requires independent proof review")
    result = evaluate(keys, values)
    result.update(ending_indices=endings, observed_events=dict(events),
                  lesson_accepts=active["accepted_turns"], observed_changes=dict(written),
                  explained_groups=0)
    return result


def rivals(keys, control):
    def read(text):
        if text == "-":
            return None, None, None, False, False, False
        quantity, output, divisor, unit = text.split(",")
        return Fraction(int(quantity)*int(output), int(divisor)), unit, int(quantity), False, False, False

    result = {"withhold": evaluate(keys, [read("-")]*len(keys))}
    for kind, names in (("raw", ("first", "last", "graph")),
                        ("names", ("position", "nearest"))):
        for name, col in zip(names, zip(*control[kind], strict=True), strict=True):
            result[name] = evaluate(keys, [read(text) for text in col])
    return result


def information(rows, keys):
    """An optimistic per-row ceiling, allowed to choose the modal gold label."""
    groups = defaultdict(Counter)
    for row, k in zip(rows, keys, strict=True):
        bags = tuple(tuple(sorted(re.findall(r"[a-z]+|[0-9]+", s.casefold()))) for s in row)
        groups[bags][k["answer"], k["unit"] if k["answer"] else None] += 1
    return dict(distinct=len(groups), conflicts=sum(len(v)>1 for v in groups.values()),
                optimistic=sum(max(c.values()) for c in groups.values()))
