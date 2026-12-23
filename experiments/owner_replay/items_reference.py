"""Independent reference on new wording. No access to development keys."""
import json

import torch

from experiments.owner_choice import plain
from . import live, verbs_reference


INPUTS = "e033465755ff12945b4fccb07d82584ddd7ae4c808519f1268ff9e0342edce52"


def rows():
    return verbs_reference.rows("items_blind.json", INPUTS)


def schedule():
    return verbs_reference.schedule(rows())


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(dict(inputs=INPUTS, **live.reference(prompts=schedule()))))
