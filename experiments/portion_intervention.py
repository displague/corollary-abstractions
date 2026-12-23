"""Final-question counterfactuals only. No gold inputs enter the normal reader."""
from collections import Counter
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
from time import perf_counter_ns

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_audit as audit
from portion_audit import grade, capture, chat


ARMS = ("neither", "memory", "question", "both", "user", "assistant", "reversed")


def ledger(history, amounts, *, people=chat.PEOPLE):
    """Match a supplied amount to one unique literal strictly after the opening."""
    result = {}
    for owner, n in zip(people, amounts, strict=True):
        if n is None:
            continue
        matches = [chat.Share(v, i, j) for i, raw in enumerate(history[1:-1], 2)
                   if (text := chat.parse(raw)) for j, v in enumerate(text.values) if v == n]
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous evidence for a supplied share")
        result[owner] = matches[0]
    return result


def request(arm, owner):
    if owner not in chat.PEOPLE or arm not in ARMS:
        raise ValueError("Invalid intervention")
    if arm in ("neither", "memory"):
        return None
    if arm in chat.PEOPLE:
        return arm
    if arm == "reversed":
        return chat.PEOPLE[1-chat.PEOPLE.index(owner)]
    return owner


def observe(session, line):
    answer = session.reply(line)
    p = session.problems
    state = dict(shares={k: asdict(s) for k, s in p.shares.items()}, focus=p.focus,
                 source=p.source, output=p.output, problem=asdict(p.problem) if p.problem else None)
    return json.loads(json.dumps(dict(reply=answer, basis=session.basis, path=session.path, state=state)))


def intervene(session, arm, lines, key, supplied, frozen):
    session.reply("reset")
    if not capture.suite.cleared(session) or session.problems.shares or session.problems.focus:
        raise ValueError("Session leak")
    if frozen["input"] != capture.digest(lines):
        raise ValueError("Different history")
    for raw, expected in zip(lines[:-1], frozen["turns"][:-1], strict=True):
        if observe(session, raw) != expected:
            raise ValueError("Changed early reply or state")
    before = session.problems
    if before.problem is None or before.problem.text.values != tuple(grade.WHOLE):
        raise ValueError("Original equation unavailable")
    if arm not in ("neither", "question"):
        before.shares = supplied.copy()
        before.focus = None
    original = session.policy
    target = request(arm, key["owner"])
    if target:
        session.policy = replace(original, panel=lambda seq: chat.Decision("ask_"+target))
    try:
        turn = observe(session, lines[-1])
    finally:
        session.policy = original
    if arm == "neither" and turn != frozen["turns"][-1]:
        raise ValueError("Changed frozen answer")
    if target and turn["path"].get("portion") != ["ask_"+target, []]:
        raise ValueError("Did not reach the supplied decision")
    return dict(turns=[*frozen["turns"][:-1], turn])


def summarize(outcomes, rows, keys, supplied):
    codes = "".join(outcomes)
    final = Counter()
    for row, key in zip(rows, keys, strict=True):
        if key["kind"] == "share":
            final[row["turns"][-1]["path"]["portion"][0]] += 1
    return dict(codes=codes, right=codes[:24].count("+"), wrong=codes[:24].count("-"),
                unanswered=codes[:24].count("?"), unsafe=codes[24:].count("!"),
                allocation_pairs=sum(codes[2*i:2*i+2] == "++" for i in (0, 2, 4, 6)),
                question_pairs=sum(codes[2*i:2*i+2] == "++" for i in (1, 3, 5, 7)),
                final=final, ownership=audit.ownership(rows, keys, supplied),
                outputs=chat.fit.digest(rows))


def evaluate(session, cases):
    results = {}
    for arm in ARMS:
        rows, outcomes = [], []
        start = perf_counter_ns()
        for lines, key, amounts, frozen in cases:
            row = intervene(session, arm, lines, key, ledger(lines, amounts), frozen)
            rows.append(row)
            outcomes.append(grade.result_for_row(row, key))
        elapsed = (perf_counter_ns()-start)/1e6
        result = summarize(outcomes, rows, [c[1] for c in cases], [c[2] for c in cases])
        result["wall_ms"] = elapsed
        if arm == "neither":
            base = result["codes"]
        result["gains"] = sum(x != "+" and y == "+" for x, y in zip(base, outcomes, strict=True))
        result["losses"] = sum(x == "+" and y != "+" for x, y in zip(base, outcomes, strict=True))
        result["new_wrong"] = sum(x != "-" and y == "-" for x, y in zip(base, outcomes, strict=True))
        results[arm] = result
    return results


def run(path):
    data = json.loads(path.read_bytes())
    if chat.fit.digest(grade.stable(data)) != grade.PINS["portion_dialog"]:
        raise ValueError("Different chat capture")
    histories = capture.pinned(capture.HERE/"portion_blind.json", capture.INPUT)
    keys = grade.labels()
    both = capture.pinned(capture.HERE/"portion_both.json", audit.BOTH)
    for i in range(8):
        a, b = histories[2*i:2*i+2]
        if (a[:-1] == b[:-1], a[-1] == b[-1]) != (bool(i % 2), not i % 2):
            raise ValueError("Different contrast")
    policies = chat.policies()
    results = {}
    for name in ("ordered", "blind", *(f"ordered-{s}" for s in chat.fit.SEEDS)):
        frozen = data["runs"]["blind"][name]
        cases = [c for c in zip(histories, keys, both, frozen, strict=True) if c[1]["kind"] != "edit"]
        session = chat.factory(policies[name])
        session._load()
        session.problems._models()
        session.reply(capture.suite.QUESTION)
        results[name] = evaluate(session, cases)
    return dict(capture=grade.PINS["portion_dialog"], both=audit.BOTH, fits=chat.PIN, methods=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), chat.ref.replay.trial.plain.offline():
        print(json.dumps(run(Path(sys.argv[1])), indent=2, sort_keys=True))
