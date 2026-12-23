"""Freeze the opening. Only the follow-up readers differ from the previous panel."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import clause_reference
import plan_capture as prior
from plan_capture import chat, HERE, compare, pinned
import portion_fit as fit


FIT = "e6f0a949ad1f9ca30cd68b71d28ebcd135c717dfb2090c14596dfbb7ddc36c2c"
PREVIOUS = "98ff0dc631171ef85a70659cc704a2b6dc682ad9a605519f8d1dc1924cb7d68b"
ARMS = (*fit.ARMS, "repeat")


def policies():
    old = prior.policies()
    previous = old["ordered"]
    methods = dict(base=old["base"], previous=previous)
    root = chat.prior.ROOT
    record = pinned(root/"clause_fit.json", FIT)
    readers = fit.load(root/"clause-fits", record, include_repeat=True)
    for arm in ARMS:
        view = "ordered" if arm == "repeat" else arm
        voters = tuple(readers[f"{arm}-{seed}"] for seed in fit.SEEDS)
        methods[arm] = replace(previous, panel=chat.prior.Panel(view, voters))
        for seed, voter in zip(fit.SEEDS, voters, strict=True):
            methods[f"{arm}-{seed}"] = replace(previous, panel=chat.prior.Panel(view, (voter,)))
    return methods


def schedules():
    old = prior.schedules()
    return dict(blind=clause_reference.schedule(HERE), plans=old.pop("blind"), **old)


def run():
    return dict(inputs=clause_reference.INPUT, fit=FIT, previous=prior.FIT,
                **compare(policies, schedules(), chat.factory))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (prior.fit.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        if sys.argv[1:] == ["--retention"]:
            import portion_retention
            report = portion_retention.run(policies, PREVIOUS, chat.factory)
        elif not sys.argv[1:]:
            report = run()
        else:
            raise SystemExit("Unknown capture")
        print(json.dumps(report, sort_keys=True, allow_nan=False, indent=2 if "runs" not in report else None))
