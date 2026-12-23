"""Independent reference on new wording. No access to development keys."""
import json

import torch

from experiments.owner_choice import plain
from . import live, verbs_reference


INPUTS = "a89fb48b31e0d59d7f794d5a267a1c72d5c99a2ca38ff27a09a9313748ec6a7b"


def rows():
    return verbs_reference.rows("initial_facts_blind.json", INPUTS)


def schedule():
    return verbs_reference.schedule(rows())


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(dict(inputs=INPUTS, **live.reference(prompts=schedule()))))
