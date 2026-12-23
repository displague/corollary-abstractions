"""Run already opened writers and capture an unkeyed new speaker test."""
import argparse
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import judges, lexical_reference, lexical_sessions as sessions


def run(mode):
    factory = judges.Factory()
    factory.header["call_scope"] = [judges.SELECTED, *judges.SWAPS]
    if mode == "retention":
        return sessions.retention(factory)
    if mode == "lexical":
        return sessions.capture(factory, lexical_reference)
    if mode == "fresh":
        from . import judges_reference
        return sessions.capture(factory, judges_reference)
    if mode == "unseen":
        from . import unseen_reference
        return sessions.capture(factory, unseen_reference)
    return sessions.opened(factory, mode)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", choices=(*sessions.speech_sessions.COHORTS, "speech",
                                          "retention", "lexical", "fresh", "unseen"))
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(parser.parse_args().cohort)))
