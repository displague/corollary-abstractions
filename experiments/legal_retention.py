"""Recheck the historical public results against the collision-only proposal."""
from collections import Counter
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import legal_reader as legal
import portion_retention as retained


def run(audit=False, preserve=False):
    stats = Counter()

    def options():
        base = legal.chat.policies()["base"]
        return dict(base=base, ordered=legal.Proposal(base, stats, audit, preserve))

    data = retained.run(options, factory=legal.factory)
    if not stats["openings"] or stats["failures"] or (audit and stats["audited"] != stats["openings"]):
        raise ValueError("Incomplete legal replay")
    return dict(stats=stats, **data)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), retained.replay.trial.plain.offline():
        print(json.dumps(run(audit="--audit" in sys.argv[1:], preserve="--preserve" in sys.argv[1:]),
                         sort_keys=True, indent=2, allow_nan=False))
