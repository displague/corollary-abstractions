"""Separate rejecting a pair from rejecting an entire question.

Registration after opening the vector results. Keep both learned pair rankings
fixed. Suppress only the final MISSING option, on every request in all four
cohorts. Expect at least 50 more SVAMP answers for each of lexical and mentions
and more additional wrong numbers than right answers. Expect no score above
285, fewer than eight complete pairs on the third writer, and at least seven
wrong numbers on eight unknowns. This unsafe diagnostic cannot be promoted.
"""
import json
from unittest.mock import patch

import torch

from . import role_score as score, role_vectors as vectors, vector_role_trial as trial


def run():
    models, ledger = trial.verify()
    encoder = trial.checked_encoder(ledger)
    methods = {}
    for arm in vectors.ARMS:
        infer = vectors.reader(arm, models[arm], encoder, allow_missing=False)
        methods[arm] = dict(fresh=score.fresh(infer, third=True), public=score.public(infer),
                            first=score.fresh(infer), second=score.fresh(infer, second=True))
    return dict(methods=methods, pin=trial.PIN, encoder=encoder.info, threads=torch.get_num_threads(),
                torch=str(torch.__version__), blind=score.THIRD, keys=score.THIRD_KEYS)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (patch("socket.socket.connect", side_effect=AssertionError("network")) as dial,
          patch("socket.socket.connect_ex", side_effect=AssertionError("network")) as dial_ex):
        result = run()
        dial.assert_not_called()
        dial_ex.assert_not_called()
    print(json.dumps(result, indent=2, sort_keys=True))
