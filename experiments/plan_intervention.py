"""ADR 0147 opened diagnostics, never model scores. Keep every Chat gate live.

Predictions before intervention: direct execution and supplying all three
inputs each give eight correct numbers. Reversing the supplied question gives
zero. At least one handover is skipped unaided. Opening alone misses at least
one answer. These are address and number checks, not checks of unit prose.
"""
from collections import Counter
from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import plan_capture as capture
import portion_intervention as probe
from plan_capture import chat, HERE, plan_reference
from portion_score import batch, public, stable


CAPTURE = "800f105caa4c87f88096e1b81d3d2eb18ceff469176195300fe9c8f992ba61c4"
KEYS = "4618de4c232b851a2b9cf75b6f0e4260e82caf9f7943684abe3561b7bafad731"
PEOPLE = chat.prior.PEOPLE
FACTORS = ("opening", "shares", "question")


@dataclass(frozen=True)
class Case:
    lines: list
    owner: str
    answer: Fraction
    problem: chat.Problem
    shares: dict
    frozen: list

    @property
    def plan(self):
        return ("ratio", *self.problem.program[1:], self.problem.target)

    def intact(self, turn):
        p = self.problem
        return batch(turn) == (json.loads(json.dumps(asdict(p))), p.text.unit(p.source),
                               p.text.unit(p.target))


def case(lines, key, row):
    if row["input"] != probe.capture.digest(lines) or len(row["turns"]) != 3 or len(lines) != 3:
        raise ValueError("Different frozen history")
    text = chat.parse(lines[0])
    plan = ("ratio", key["i"], key["j"], key["d"], key["t"])
    if not chat.model.accepts(text) or plan not in chat.model.plans(len(text.values)):
        raise ValueError("Unavailable opening")
    problem = chat.Problem(text, ("new", *plan[1:4]), plan[-1])
    amounts = [key[p] for p in PEOPLE]
    if (key["kind"] not in PEOPLE or min(amounts) <= 0 or len(set(amounts)) != 2
            or sum(amounts) != key["total"] or key["total"] != text.values[problem.source]):
        raise ValueError("Invalid split")
    return Case(lines, key["kind"], Fraction(key["answer"]), problem,
                probe.ledger(lines, amounts), row["turns"])


def load(directory):
    dialog = stable(json.loads((directory/"plan_dialog.json").read_bytes()))
    if (capture.fit.digest(dialog) != CAPTURE or dialog["inputs"] != plan_reference.INPUT
            or dialog["fit"] != capture.FIT):
        raise ValueError("Changed Chat capture")
    histories = plan_reference.schedule(HERE)
    keys = capture.pinned(HERE/"plans_keys.json", KEYS)
    rows = dialog["runs"]["blind"]["ordered"]
    cases = [case(h, k, r) for h, k, r in zip(histories, keys, rows, strict=True)
             if len(h) == 3 and k["kind"] in PEOPLE]
    if [c.owner for c in cases] != list(PEOPLE)*4 or len({tuple(c.lines[:2]) for c in cases}) != 4:
        raise ValueError("Expected four pairs")
    for a, b in zip(cases[::2], cases[1::2], strict=True):
        if (a.lines[:2] != b.lines[:2] or a.lines[2] == b.lines[2] or a.answer == b.answer
                or a.plan != b.plan or a.shares != b.shares or a.frozen[:2] != b.frozen[:2]):
            raise ValueError("Changed question contrast")
    return cases


def replay(session, c, opening, shares, question, reverse=False):
    session.reply("reset")
    p = session.problems
    if (not probe.capture.suite.cleared(session) or session.local or session.scale.assist
            or p.shares or p.focus or p.turn):
        raise ValueError("Session leak")
    policy = session.policy
    first = replace(policy, opening=lambda text: c.plan) if opening else policy
    with patch.object(session, "policy", first):
        start = probe.observe(session, c.lines[0])
    split = probe.observe(session, c.lines[1])
    if not opening or c.frozen[0]["path"].get("plan") in (None, list(c.plan)):
        if [start, split] != c.frozen[:2]:
            raise ValueError("Changed frozen prefix")
    elif start["path"].get("plan") != list(c.plan) or not c.intact(start):
        raise ValueError("Supplied plan changed")

    # Do not invent a problem after a failed opening. Preserve the actual
    # allocation turn separately from the state supplied to the last turn.
    if shares and p.problem is not None:
        p.shares = c.shares.copy()
        p.focus = None
    stored = {k: asdict(s) for k, s in p.shares.items()}
    last = policy
    if question:
        owner = probe.request("reversed" if reverse else "question", c.owner)
        last = replace(policy, panel=lambda seq: chat.prior.Decision("ask_"+owner))
    with patch.object(session, "policy", last):
        end = probe.observe(session, c.lines[2])
    if not (opening or shares or question) and end != c.frozen[2]:
        raise ValueError("Changed frozen answer")
    if question and "portion" in end["path"] and end["path"]["portion"] != ["ask_"+owner, []]:
        raise ValueError("Supplied question changed")
    return start, split, stored, end


def handover(read, correct):
    if read is None:
        return "skipped"
    return "right" if correct else "wrong"


def summarize(cases, rows):
    """Count opening and observed allocation once per pair, before supplying shares.

    Ready means exact inputs at the question. Exact additionally requires
    the right number, owner, focus and unchanged evidence through the answer.
    """
    opening, allocation, question = Counter(), Counter(), Counter()
    actions = Counter()
    codes = ""
    exact = ready = 0
    for i, (c, (first, split, stored, end)) in enumerate(zip(cases, rows, strict=True)):
        want = {k: asdict(s) for k, s in c.shares.items()}
        if i % 2:
            if rows[i][:3] != rows[i-1][:3]:
                raise ValueError("Final question affected earlier state")
        else:
            plan = first["path"].get("plan")
            opening[handover(plan, plan == list(c.plan) and c.intact(first))] += 1
            action = split["path"].get("portion")
            allocation[handover(action, split["state"]["shares"] == want)] += 1
            if action:
                actions[action[0]] += 1
            ready += c.intact(split) and stored == want
        action = end["path"].get("portion")
        asked = action == ["ask_"+c.owner, []]
        question[handover(action, asked)] += 1
        value = public.extract(end["reply"])
        codes += "?" if type(value) is not Fraction else "+" if value == c.answer else "-"
        exact += (codes[-1] == "+" and asked and c.intact(first) and c.intact(split) and c.intact(end)
                  and stored == end["state"]["shares"] == want and end["state"]["focus"] == c.owner)
    prefixes = dict(opening=opening, allocation=allocation, actions=actions, ready=ready)
    return dict(codes=codes, right=codes.count("+"), wrong=codes.count("-"), unanswered=codes.count("?"),
                pairs=sum(codes[i:i+2] == "++" for i in range(0, len(codes), 2)), exact=exact,
                prefixes=prefixes, question=question, outputs=capture.fit.digest(rows))


def evaluate(session, cases):
    arms = {}
    prefixes = {}
    combinations = {"+".join(k for k, on in zip(FACTORS, flags, strict=True) if on) or "none": flags
                    for flags in product((False, True), repeat=3)}
    combinations["reversed"] = (True, True, True)
    for name, flags in combinations.items():
        rows = [replay(session, c, *flags, reverse=name == "reversed") for c in cases]
        # Only the opening can affect turns one and two. Only that and the
        # shares intervention can affect the ledger just before turn three.
        for size in (1, 2):
            prefix = [r[:size+1] for r in rows]
            if prefixes.setdefault(flags[:size], prefix) != prefix:
                raise ValueError("Later intervention affected earlier turns or state")
        arms[name] = summarize(cases, rows)
    return arms


def run(directory):
    cases = load(directory)
    direct = sum(c.problem.compute(c.shares[c.owner].amount)[0] == c.answer for c in cases)
    session = chat.factory(capture.policies()["ordered"])
    session._load()
    session.problems._models()
    session.reply(probe.capture.suite.QUESTION)
    arms = evaluate(session, cases)
    base = arms["none"]
    stages = (base["prefixes"]["opening"], base["prefixes"]["allocation"], base["question"])
    predictions = dict(direct_all=direct == 8, supplied_all=arms["+".join(FACTORS)]["right"] == 8,
                       reversed_zero=arms["reversed"]["right"] == 0,
                       opening_incomplete=arms["opening"]["right"] < 8,
                       skipped=any(counter["skipped"] for counter in stages))
    return dict(diagnostic=True, inputs=plan_reference.INPUT, keys=KEYS, capture=CAPTURE, fit=capture.FIT,
                prefixes=4, questions=8, direct_right=direct, predictions_met=predictions, arms=arms)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (capture.fit.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, allow_nan=False))
