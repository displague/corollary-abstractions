"""Seal single-turn captures including program state before opening their answers."""
from collections import Counter
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments.legal_reference import INPUT, schedule
import legal_reader as legal
import portion_capture as cap
from portion_capture import chat


SCREEN = (("baking", "cookies", "eggs"), ("making", "dresses", "zippers"),
          ("packing", "parcels", "stickers"), ("painting", "fences", "buckets"),
          ("planting", "orchards", "trees"), ("building", "bridges", "cables"),
          ("filling", "vases", "flowers"), ("raising", "chickens", "bags"),
          ("buying", "tickets", "dollars"), ("making", "necklaces", "pearls"))


def screen():
    return [[f"I'm {verb} 72 {x}. It calls for 4 {y} for every dozen {x}. How many {y} do I need?"]
            for verb, x, y in SCREEN]


def run(preserve=False):
    fresh = [[line] for line in schedule(cap.HERE)]
    stats = Counter()
    base = chat.policies()["base"]
    options = dict(base=base, legal=legal.Proposal(base, stats, preserve=preserve))
    data = cap.compare(lambda: options, dict(blind=fresh, screen=screen()), factory=legal.factory)
    return dict(inputs=INPUT, stats=stats, **data)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (chat.ref.replay.trial.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run("--preserve" in sys.argv[1:]), sort_keys=True, allow_nan=False))
