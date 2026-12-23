"""Replay both Qwen prompts on new three-turn histories in one offline process."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch
from experiments import plan_reference


INPUT = "86a12084bbf022b0ca166d591b5d803d1653b135b9ac4252673de6f9d2f5bd63"


def schedule(directory):
    raw = (directory/"people_blind.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != INPUT:
        raise ValueError("Unknown writer")
    rows = json.loads(raw)
    if len(rows) != 72 or any(len(r) != 3 or not all(r) for r in rows):
        raise ValueError("Invalid history")
    return rows


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plan_reference.history.plain.offline(), torch.inference_mode():
        results = plan_reference.run(Path(sys.argv[1]), reader=schedule, inputs=INPUT)
        print(json.dumps(results, sort_keys=True, allow_nan=False))
