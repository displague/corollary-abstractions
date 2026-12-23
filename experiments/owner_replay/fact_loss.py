"""Supply one class of addresses at a time on two opened cohorts. See FACT_LOSS.md."""
from dataclasses import replace
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import frame_inputs, initial_facts as study, initial_facts_score as score
from . import live, verbs_intervene as probe, verbs_score


FIELDS = {"act": ("act",), "head": ("box",), "owner": ("owner",),
          "objects": ("owner", "box"), "verbs": ("mine", "theirs")}
MODES = ("natural", *FIELDS, "initial", "revision", "all")


def intervene(predicted, annotated, step, mode):
    if mode in FIELDS:
        return replace(predicted, **{k: getattr(annotated, k) for k in FIELDS[mode]})
    if mode not in MODES:
        raise ValueError("Unknown intervention")
    return probe.supply(predicted, annotated, step, mode)


def examples(rows, keys, labels):
    # Count each actual statement once per story rather than once per question.
    observations, proposals = [], []
    for i, (story, key) in enumerate(zip(rows, keys, strict=True)):
        for j, line in enumerate(story["facts"]):
            tokens = learn.tokenize(line)
            observations.append((tokens, probe.annotation(tokens, key, labels[8*i], j)))
        for j, line in enumerate(story["branches"]):
            tokens = learn.tokenize(line)
            proposals.append((tokens, probe.annotation(tokens, key, labels[8*i+2*j], 2)))
    return observations, proposals


def diagnose(factory, cohort, keys_file, pin, report):
    saved = json.loads((study.model.fit.ROOT/report).read_bytes())
    if (saved["inputs"] != cohort.INPUTS or saved["keys"] != pin
            or saved["details"]["chat"]["variants"] != study.PINS):
        raise ValueError("Wrong cohort or weights")
    rows = cohort.rows()
    keys = live.read(keys_file, pin)
    labels = verbs_score.expected(rows, keys)
    results = probe.replay(rows, keys, labels, cohort.schedule(), factory, saved, "joint", MODES, intervene,
                           track_insertions=True)
    observations, proposals = examples(rows, keys, labels)
    encoded = {k: frame_inputs.collisions(lines, factory.panel.vocab) for k, lines in (
        ("observations", observations), ("proposals", proposals), ("both", observations+proposals))}
    shared = score.collisions(keys, labels, {k: dict(primary=v["scores"]) for k, v in results.items()})
    return dict(inputs=cohort.INPUTS, keys=pin, control=saved["digest"], encoded=encoded,
                same_owner_and_head=shared, diagnostics=results)


def run():
    panels, _ = study.create()
    factory = panels["joint"]
    return dict(first=diagnose(factory, score.opened, "verbs_keys.json", verbs_score.KEYS,
                               "initial_facts_opened.json"),
                second=diagnose(factory, score.fresh, "initial_facts_keys.json", score.KEYS,
                                "initial_facts_fresh.json"))


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
