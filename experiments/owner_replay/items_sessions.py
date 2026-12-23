"""Sealed item sessions through the same Chat entrance as the previous trials."""
import argparse
import json
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import balanced_models, counted_fit, counted_panels, initial_facts, initial_facts_reference
from . import items, observer_model, observer_vote, verbs, verbs_reference, verbs_sessions


ARMS = ("plain", "joint", "items", "omit", "modified", "other", "absent", "shuffled", *verbs.SINGLES)
PINS = dict(opening=initial_facts.PINS["joint"], counted=balanced_models.PINS["project"],
            modified=counted_panels.FOLLOWUP_PIN)


class Factory:
    def __init__(self):
        panels, self.header = initial_facts.create()
        self.joint = panels["joint"]
        start = perf_counter_ns()
        self.panel, self.singles = balanced_models.readers("project")
        end = perf_counter_ns()
        fitted = observer_model.qualify_files(counted_panels.load(counted_fit.FOLLOWUP))
        _, self.modified = observer_vote.qualify_panels(
            fitted, ("words",), acts=counted_fit.ACTS, reading=counted_panels.Roles)["words"]
        self.header.update(variants=PINS, selected="items", panel_ms=(end-start)/1e6)

    def __call__(self, name="items"):
        if name not in ARMS[2:] and name != "reference":
            raise ValueError("Unknown candidate")
        reader = self.joint.panel
        counted = self.singles.get(name, self.modified if name == "modified" else self.panel)
        if name == "reference":
            reader, counted = reader.reference, counted.reference
        method = name if name in ("other", "absent", "shuffled") else "minilm"
        return items.Candidate(self.joint.prior(), reader, self.joint.dictionary, counted,
                               method, include_item=name != "omit")


def capture(source):
    from dialogue import Chat

    factory = Factory()
    prompts = source.schedule()
    lines = sorted({s for p in prompts for s in p})
    factory.header["parity"] = {k: observer_vote.compare(p, lines) for k, p in
                                (("joint", factory.joint.panel), ("items", factory.panel),
                                 ("modified", factory.modified))}
    chats = dict(plain=Chat(), joint=Chat(candidate=factory.joint()))
    chats.update({k: Chat(candidate=factory(k)) for k in ARMS[2:]})
    return verbs_sessions.collect(source.INPUTS, prompts, factory.header, chats, factory,
                                  "items", reference=factory("reference"))


def run(mode):
    if mode == "retention":
        f = Factory()
        return verbs_sessions.retention("items", setup=(f, None, f.header))
    if mode == "capture":
        from . import items_reference
        return capture(items_reference)
    return capture(verbs_reference if mode == "verbs" else initial_facts_reference)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("capture", "retention", "verbs", "opening"))
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(parser.parse_args().mode)))
