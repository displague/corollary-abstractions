"""Collect independent sessions before reading any answers. See OPENINGS.md."""
import argparse
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import initial_facts, initial_facts_reference, verbs_reference


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("capture", "opened", "retention"))
    mode = ap.parse_args().mode
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        if mode == "retention":
            data = initial_facts.retention()
        else:
            source = initial_facts_reference if mode == "capture" else verbs_reference
            data = initial_facts.capture(source)
        print(json.dumps(data))
