"""Repeat full histories across all six run orders, holding the other modules fixed."""
from itertools import permutations
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_capture as capture
from asking_capture import reader, public, opened, chat, trial


def run(data):
    histories = capture.histories()
    if data["inputs"] != capture.INPUT or data["fits"] != reader.PIN:
        raise ValueError("Different sealed experiment")
    base = opened.reader.compose()[0]["full"]
    models, setup = reader.compose(base)
    names = ("always", "ordered", "typed")
    models["always"] = opened.controls(base)["always"]
    sessions = {name: chat.factory(models[name]) for name in names}
    for c in sessions.values():
        c._load()
        c.problems._models()
        c.reply(opened.SUITE.QUESTION)
    panel = models["ordered"].decide.voters
    before, retries = panel.calls, panel.fallbacks
    rounds = []
    for order in permutations(names):
        clocks = dict(order=order)
        for name in order:
            rows = opened.sessions(sessions[name], histories)
            for row, sealed in zip(rows, data["runs"][name], strict=True):
                if json.loads(json.dumps(dict(row, ns=None))) != dict(sealed, ns=None):
                    raise ValueError("History changed")
            clocks[name] = public.timing(rows)
        rounds.append(clocks)
    calls = panel.calls-before
    if (calls != len(rounds)*sum("ask" in e for row in data["runs"]["ordered"] for e in row["paths"])
            or not 0 <= panel.fallbacks-retries < calls):
        raise ValueError("Unexpected call count")
    return dict(inputs=capture.INPUT, fits=reader.PIN, setup=setup, rounds=rounds,
                calls=calls, retries=panel.fallbacks-retries, errors=panel.qualification_errors)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), trial.plain.offline():
        print(json.dumps(run(json.loads(Path(sys.argv[1]).read_bytes())), indent=2, sort_keys=True))
