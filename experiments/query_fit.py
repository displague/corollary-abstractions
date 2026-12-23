"""Repeat the frozen portion training procedure with contrastive lessons added."""
import json
from pathlib import Path
import sys

import torch

from owner_choice import plain
import portion_fit
import query_lessons


if __name__ == "__main__":
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        print(json.dumps(portion_fit.train(Path(sys.argv[1]), query_lessons.lessons()),
                         sort_keys=True, indent=2))
