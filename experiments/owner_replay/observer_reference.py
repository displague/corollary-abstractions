"""Repeat the identical live Qwen protocol for the new observer writer."""
import json
import torch

from experiments.owner_choice import plain
from . import live

INPUTS = "1ae720c661a2372b07c789b52b014ebb6b2f6584550f4c309133f06d36aff303"


def rows():
    records = live.read("first_person_blind.json", INPUTS)
    if [r["id"] for r in records] != [f"fp{i:02d}" for i in range(1, 17)]:
        raise ValueError("Changed observer roster")
    return [dict(r, id=i) for i, r in enumerate(records, 1)]


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        prompts = rows()
        if len(set(live.schedule(prompts))) != 128:
            raise ValueError("Repeated history")
        print(json.dumps(dict(inputs=INPUTS, **live.reference(rows=prompts))))
