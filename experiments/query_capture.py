"""Capture actual offline chats without access to labels or reference answers."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import portion_capture as cap
from portion_capture import HERE, chat, pinned


INPUT = "fe1407a17e6eef5eace5109a87cfcaf18ebd6c413bb4b9deaf15e9f45bb8e010"
FIT = "213cffc29bd5d28e21f81de6098faadf1b9516970c4bb4fa547846d81cbf750e"


def policies():
    old = chat.policies()
    receipt = pinned(chat.ROOT/"query_fit.json", FIT)
    models = chat.fit.load(chat.ROOT/"query-fits", receipt)
    previous = old["ordered"]
    methods = dict(base=old["base"], previous=previous)
    for arm in chat.fit.ARMS:
        panel = tuple(models[f"{arm}-{seed}"] for seed in chat.fit.SEEDS)
        methods[arm] = replace(previous, panel=chat.Panel(arm, panel))
        for seed, voter in zip(chat.fit.SEEDS, panel, strict=True):
            methods[f"{arm}-{seed}"] = replace(previous, panel=chat.Panel(arm, (voter,)))
    return methods


def schedules(directory=HERE):
    fresh = pinned(directory/"query_blind.json", INPUT)
    if len(fresh) != 66 or any(len(r) != 3 for r in fresh):
        raise ValueError("Changed question schedule")
    previous = pinned(HERE/"portion_blind.json", cap.INPUT)
    return dict(blind=fresh, previous=previous, **cap.known())


def run(directory=HERE):
    return dict(inputs=INPUT, fit=FIT, previous=chat.PIN,
                **cap.compare(policies, schedules(directory)))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (chat.ref.replay.trial.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        print(json.dumps(run(*map(Path, sys.argv[1:])), sort_keys=True, allow_nan=False))
