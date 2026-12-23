"""Replay every offline reader on identical histories without reading answer keys."""
from dataclasses import replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
from experiments import legal_reference, plan_reference
import plan_chat as chat
import plan_fit as fit
import query_capture as prior
from portion_capture import HERE, compare, pinned


FIT = "d844242c112ec0bd9bcebbbcbf990a7d3a55cb5c469970aa779dd2ffda48a3e0"
PREVIOUS = "92be1a1d5281334134e0361fed157f0a6fec2d144c7c2218ea727a0f4efb9100"


def policies():
    old = prior.policies()
    previous = old["ordered"]
    methods = dict(base=old["base"], previous=previous)
    root = chat.prior.ROOT
    record = pinned(root/"plan_fit.json", FIT)
    readers = fit.load(root/"plan-fits", record)
    for arm in fit.ARMS:
        name = "ordered" if arm == "mixed" else arm
        voters = tuple(readers[f"{arm}-{seed}"] for seed in fit.SEEDS)
        methods[name] = chat.Policy(**vars(previous), opening=chat.Panel(voters))
        for seed, voter in zip(fit.SEEDS, voters, strict=True):
            methods[f"{arm}-{seed}"] = replace(methods[name], opening=chat.Panel((voter,)))
    primary = methods["ordered"]
    for view in ("hidden", "unlinked"):
        methods[view] = replace(primary, opening=replace(primary.opening, view=view))
    return methods


def schedules():
    old = prior.schedules()
    return dict(blind=plan_reference.schedule(HERE),
                legal=[[line] for line in legal_reference.schedule(HERE)],
                query=old.pop("blind"), **old)


def run():
    return dict(inputs=plan_reference.INPUT, fit=FIT, previous=prior.FIT,
                **compare(policies, schedules(), chat.factory))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with (fit.plain.offline(), torch.inference_mode(),
          patch("local_dialogue.request", side_effect=AssertionError("Local model"))):
        if sys.argv[1:] == ["--retention"]:
            import portion_retention
            report = portion_retention.run(policies, PREVIOUS, chat.factory)
        elif not sys.argv[1:]:
            report = run()
        else:
            raise SystemExit("Unknown capture")
        print(json.dumps(report, sort_keys=True, allow_nan=False, indent=2 if "runs" not in report else None))
