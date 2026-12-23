"""Freeze the opening. Only the follow-up readers differ from the previous panel."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import people_reference
import clause_capture as prior
import people_chat as chat
from plan_capture import HERE, compare, pinned
import people_fit as fit


FIT = "0e434fb554b1fbbeb5b4e9152880d4d81c6e508e7d2b53ed8468e79245da172a"
PREVIOUS = "0d87f084232bc446f7c5f0089048acc7df7c2fa599dd44ebb35b131c2f5143d1"
ARMS = fit.ARMS


def policies():
    old = prior.policies()
    previous = old["ordered"]
    methods = dict(base=old["base"], previous=previous)
    root = chat.prior.prior.ROOT
    record = pinned(root/"people_fit.json", FIT)
    readers = fit.load(root/"people-fits", record)
    for arm in ARMS:
        voters = tuple(readers[f"{arm}-{seed}"] for seed in fit.SEEDS)
        methods[arm] = chat.Policy(**dict(vars(previous), panel=chat.Panel("ordered", voters)), view=arm)
        for seed, voter in zip(fit.SEEDS, voters, strict=True):
            methods[f"{arm}-{seed}"] = replace(methods[arm], panel=chat.Panel("ordered", (voter,)))
    methods["merged"] = replace(methods["ordered"], merge_names=True)
    return methods


def schedules():
    old = prior.schedules()
    return dict(blind=people_reference.schedule(HERE), clauses=old.pop("blind"), **old)


def run():
    return dict(inputs=people_reference.INPUT, fit=FIT, previous=prior.FIT,
                **compare(policies, schedules(), chat.factory))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (prior.prior.fit.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        if sys.argv[1:] == ["--retention"]:
            import portion_retention
            report = portion_retention.run(policies, PREVIOUS, chat.factory)
        elif not sys.argv[1:]:
            report = run()
        else:
            raise SystemExit("Unknown capture")
        print(json.dumps(report, sort_keys=True, allow_nan=False, indent=2 if "runs" not in report else None))
