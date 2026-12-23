"""Capture the reference once, without opening keys or showing it labels."""
import json

import torch

from experiments.owner_choice import learn, plain
from . import live, repair_trial


INPUTS = "9ecf6ce022dcb2216cfef9c816302d4c01b8ceb7c05569591f29fdf1db61f376"


def rows(filename="verbs_blind.json", pin=INPUTS):
    data = live.read(filename, pin)
    if [r["id"] for r in data] != list(range(1, 17)):
        raise ValueError("Expected 16 stories")
    for r in data:
        a, b = r["facts"]
        q, other = r["questions"]
        if (set(r) != {"id", "facts", "questions", "branches"} or q == other
                or len(r["branches"]) != 4 or len(set(r["branches"])) != 4
                or len({repair_trial.amount(t) for t in r["branches"]}) != 1
                or len({repair_trial.amount(t) for t in (a, b, r["branches"][0])}) != 3):
            raise ValueError("Invalid story")
        if any(not 0 < len(learn.tokenize(t)) < learn.WIDTH
               for t in (a, b, q, other, *r["branches"])):
            raise ValueError("Outside the reader's context")
    return data


def schedule(stories=None):
    prompts = [(*r["facts"], alternative, question)
               for r in (rows() if stories is None else stories)
               for alternative in r["branches"] for question in r["questions"]]
    if len(set(prompts)) != 128:
        raise ValueError("Duplicate session")
    return prompts


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(dict(inputs=INPUTS, **live.reference(prompts=schedule()))))
