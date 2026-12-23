"""Replay final-turn interventions after unsealing. Keep upstream routing live."""
from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import query_score as score
from query_score import experiment, chat, intervention, grade


def intervene(session, history, key, expected, memory, request):
    session.reply("reset")
    for text, frozen in zip(history[:2], expected["turns"][:2], strict=True):
        if intervention.observe(session, text) != frozen:
            raise ValueError("Changed prefix")
    if memory:
        session.problems.shares = score.gold(history, key)
        session.problems.focus = None
    policy = session.policy
    if request:
        session.policy = replace(policy, panel=lambda seq: chat.Decision("ask_"+request))
    try:
        result = intervention.observe(session, history[-1])
    finally:
        session.policy = policy
    if request and result["path"].get("portion") != ["ask_"+request, []]:
        raise ValueError("Supplied owner was not reached")
    if not memory and not request and result != expected["turns"][-1]:
        raise ValueError("Unexpected intervention")
    return result


def evaluate(policy, rows, histories, keys, pairs):
    session = chat.factory(policy)
    arms = ("neither", "memory", "question", "both", "user", "assistant", "whole")
    outputs = {}
    for arm in arms:
        codes = ["_"]*len(keys)
        turns = []
        for i, (lines, key, row) in enumerate(zip(histories, keys, rows, strict=True)):
            if key["kind"] == "edit":
                continue
            request = None
            if arm in score.ASK:
                request = arm
            if arm in ("question", "both") and key["kind"] in score.ASK:
                request = key["kind"]
            memory = arm not in ("neither", "question")
            turn = intervene(session, lines, key, row, memory, request)
            turns.append(turn)
            value = grade.public.extract(turn["reply"])
            codes[i] = score.code(value if type(value) is Fraction else None, key)
        outputs[arm] = dict(**score.summarize("".join(codes), keys, pairs),
                            outputs=chat.fit.digest(turns))
    return outputs


def run(directory):
    files = score.load(directory)
    schedules = experiment.schedules()
    histories = schedules["blind"]
    keys, pairs = score.labels(histories)
    panels = experiment.policies()
    frozen = files["query_dialog"]["runs"]["blind"]
    results = {n: evaluate(panels[n], frozen[n], histories, keys, pairs)
               for n in ("previous", "ordered", "blind")}
    constant = "".join(score.code(24, key) for key in keys)
    return dict(fit=experiment.FIT, inputs=experiment.INPUT, keys=score.KEYS,
                constant=score.summarize(constant, keys, pairs), results=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), chat.ref.replay.trial.plain.offline():
        print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2, allow_nan=False))
