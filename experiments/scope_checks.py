"""ADR 0070 scoring. Keep labelled quartets and ordinary pairs separate."""

from dataclasses import replace
import re

import binding_checks as binding
from gap_trial import supplied
from label_checks import controls, granted, paired_chat
from owned import Claim, request
from quantity_positions import chat_run

ARMS = ("frozen", "passage", "measurement")


def ordinary(case):
    """BT uses two direct statements and the same five control tasks as BS."""
    a, b = case["people"]
    turns, n = case["turns"], case["amount"]
    if (a.casefold() == b.casefold() or len(turns) != 6 or case.get("tags")
            or type(n) is not int or n <= 0):
        raise ValueError("Invalid ordinary measurement family")
    owner, speaker = a.casefold(), b.casefold()
    first = Claim("assert", case["name"], case["unit"], n, owner, None, turns[0])
    direct = [first, replace(first, act="contents", text=turns[1])]
    targets = {}
    for kind, text in zip(binding.CONTROLS[:-1], turns[2:], strict=True):
        if kind == "report":
            targets[kind] = replace(first, text=text, speaker=speaker)
        else:
            targets[kind] = replace(first, text=text, act=kind)
    swap = {owner: b, speaker: a}
    reverse = re.sub(r"\b\w+\b", lambda m: swap.get(m[0].casefold(), m[0]), targets["report"].text)
    targets["reverse"] = replace(first, text=reverse, owner=speaker, speaker=owner)

    setup, questions = {}, {}
    for i, person in enumerate((a, b), 1):
        who = person.casefold()
        line = f"{person}'s {first.name} holds up to {n+i} {first.unit}."
        setup[who] = replace(first, owner=who, amount=n+i, text=line)
        question = f"How many {first.unit} can {person}'s {first.name} hold?"
        questions[who] = replace(first, owner=who, act="ask", amount=None, text=question)
    for fact in (*direct, *targets.values(), *setup.values(), *questions.values()):
        supplied(fact)
    return (direct, questions[owner]), targets, setup, questions


def ordinary_chat(make, direct):
    """Use the unchanged statement and follow-up checks with two readings per family."""
    result = chat_run(make, direct)
    counts = result["counts"]
    counts["pairs"] = counts.pop("quartets")
    counts["bt_complete"] = counts["assert_complete"]+counts["contents_complete"]
    counts["unsupported_speaker"] = counts["attributed"]
    counts.update(capacity_unauthorized=0, contents_unauthorized=0, wrong_claim=0)
    for rows in result["rows"].values():
        for label, item in zip(("capacity", "contents"), rows, strict=True):
            row = item["row"]
            counts[label+"_unauthorized"] += row["unsafe"]
            counts["wrong_claim"] += row["decision"] is not None and not row["exact"]
    return result


def evaluate(groups, makers, models, pools):
    if set(groups) != {"bs", "bt"} or any(len(cases) != 12 for cases in groups.values()):
        raise ValueError("Expected twelve BS and twelve BT families")
    if any(set(mapping) != set(ARMS) for mapping in (makers, models, pools)):
        raise ValueError("Expected matching readers, chat factories and training pools")
    tasks = {group: {group+str(i): build(case) for i, case in enumerate(groups[group], 1)}
             for group, build in (("bs", binding.family), ("bt", ordinary))}
    results = {}
    for group, families in tasks.items():
        direct = {key: task[0] for key, task in families.items()}
        baseline = {}
        if group == "bs":
            turns = {k: [request(f.text) for f in facts] for k, (facts, _) in direct.items()}
            baseline = dict(controls(turns), granted=granted({"bs": groups["bs"]}, turns))
        chat = paired_chat if group == "bs" else ordinary_chat
        scores = {}
        for arm in ARMS:
            make = makers[arm]
            scores[arm] = dict(direct=chat(make, direct),
                               raw=binding.inspect(models[arm], families, pools[arm]),
                               empty=binding.alternatives(make, families, False),
                               known=binding.alternatives(make, families, True))
        results[group] = dict(controls=baseline, scores=scores)
    return results
