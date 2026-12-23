"""ADR 0150 second writer. The capture does not read any labels for these messages."""
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import links_capture as first


INPUT = "ba91710ae15b2e257af91c71ae222504812d8d6fc5aef726c73f5d4bda645a98"


def schedule():
    rows = first.pinned(first.HERE/"links_repeat.json", INPUT)
    if len(rows) != 56 or any(set(r) != {"text", "source", "output"} for r in rows):
        raise ValueError("Unexpected replication schedule")
    return rows


def run():
    rows = schedule()
    return {name: first.run(rows, inputs=INPUT, typed=name == "typed")
            for name in ("original", "typed")}


if __name__ == "__main__":
    torch.set_num_threads(1)
    with first.plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, allow_nan=False, indent=2))
