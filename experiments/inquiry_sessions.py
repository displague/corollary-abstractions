"""Alternating paired whole-history costs against the original sealed replies."""
from pathlib import Path
import json
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import inquiry_capture as trial
import inquiry_score as score
from owner_choice.report import timing


def run(folder):
    data, shared, numeric = trial.grade.trial.load(folder)
    score.run(data, shared, numeric)
    histories = trial.histories()
    chats, options, _ = trial.build()
    panel = options["ordered"].permit.vote
    start = panel.calls, panel.fallbacks
    arms = ("ordered", "typed")
    results = []
    for phase in range(6):
        elapsed = {arm: [] for arm in arms}
        for i, lines in enumerate(histories):
            for arm in (arms if (i+phase) % 2 else arms[::-1]):
                session = trial.session(chats[arm], lines)
                duration = session["ns"]
                original = data["runs"]["split"][arm][i]
                if dict(original, ns=duration) != json.loads(json.dumps(session)):
                    raise ValueError("Different history")
                elapsed[arm].append(dict(ns=duration))
        results.append({arm: timing(rows) for arm, rows in elapsed.items()})
    calls, retries = panel.calls-start[0], panel.fallbacks-start[1]
    if not 0 <= retries < calls:
        raise ValueError("Missing native work")
    return dict(ordered=score.ORDERED, calls=calls, retries=retries, rounds=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(Path(sys.argv[1])), sort_keys=True, indent=2))
