"""Score ending interventions, fixed older tasks and the independent third writer."""
import json

import torch

from experiments.owner_choice import plain
from . import balanced_models, counted_stress as old, counted_panels, counted_ud, live


INPUTS = "70a412bcbde57280e8294f9bc65d1d2d5c350839885f8f452636bac46a43d8a9"
KEY = "7cb8d3fe71a45358830a9b8d0c2d0be88c8c661690e1eaaa641652e8b5d1084a"


def difference(current, previous, new):
    """Keep incremental data only after reproducing the earlier methods and parity."""
    delta = {}
    if current.keys() != previous.keys():
        raise ValueError("Changed evaluation groups")
    for group, report in current.items():
        changed = {}
        for name in ("methods", "parity"):
            changed[name] = {k: report[name].pop(k) for k in report[name].keys() & new}
        if (report != previous[group] or changed["methods"].keys() != new
                or changed["parity"].keys() != {k for k in new if "-" not in k}):
            raise ValueError("Changed baseline or missing reader")
        delta[group] = changed
    return delta


def run():
    extra = {}
    for arm in balanced_models.PINS:
        name = "balanced_" + arm
        extra[name], singles = balanced_models.readers(arm)
        extra.update({name+"-"+k.split("-")[1]: v for k, v in singles.items()})
    prior = json.loads((old.fit.fit.ROOT/"counted_stress.json").read_bytes())
    current = old.run(extra=extra)
    result = {k: difference(current[k], prior[k], set(extra)) for k in ("groups", "flags")}
    panels = {**counted_panels.readers(followup=True), **extra}
    rows = old.base.project(live.read("balanced_lines.json", INPUTS), live.read("balanced_key.json", KEY), True)
    old_box = old.contrast_score.panel(old.initial_facts.load("joint"))
    novel = old.reports(rows, panels, old_box, paired=True, full=True)
    picked = extra["balanced_project"]
    novel["population"] = old.population(rows, picked.vocab, counted_ud.load("train")[0])
    return dict(**result, fresh=novel, inputs=INPUTS, key=KEY, panels=balanced_models.PINS,
                checks=old.base.fresh_checks(rows), timing=old.base.benchmark(rows, picked))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
