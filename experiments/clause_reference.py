"""Replay both Qwen prompts on new three-turn histories in one offline process."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import torch
from experiments import plan_reference


INPUT = "029243346303bcc056f7c7de8557bc61bb9afa26a47dabd646a66c2d5e7a07de"


def schedule(directory):
    raw = (directory/"clauses_blind.json").read_text(encoding="utf8")
    if sha256(raw.encode()).hexdigest() != INPUT:
        raise ValueError("Unknown writer")
    rows = json.loads(raw)
    if len(rows) != 60 or any(len(r) != 3 or not all(r) for r in rows):
        raise ValueError("Invalid history")
    return rows


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plan_reference.history.plain.offline(), torch.inference_mode():
        results = plan_reference.run(Path(sys.argv[1]), reader=schedule, inputs=INPUT)
        print(json.dumps(results, sort_keys=True, allow_nan=False))
