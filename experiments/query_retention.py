"""Repeat public and writer checks against both the previous and underlying readers."""
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_retention as retained
import query_capture as experiment


PREVIOUS = "d3270d662637e14b620fa98832f36cad5b57885dfc07092de96899bbb8469610"


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), retained.replay.trial.plain.offline():
        result = retained.run(experiment.policies, PREVIOUS)
        print(json.dumps(dict(fit=experiment.FIT, **result), sort_keys=True, indent=2, allow_nan=False))
