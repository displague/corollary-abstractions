"""Opened name substitution experiment, never a routing or decision rule.

Prediction after seeing ten unsupported whole answers: each of the six third
parties maps to unknown. For the new ordered reader, replacing only that
token with all eight training names will at least halve the whole votes
against eight unseen replacements. Expect at least one unsupported whole
vote even with a familiar name. No new replies count as independent cases.
"""
from collections import Counter
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import clause_capture as capture
import clause_score as grade
from portion_lessons import _OTHER


# Explicit post-hoc annotations for the six distinct missing-evidence questions.
MENTIONS = ("nadia", "margo", "felix", "priya", "sven", "ruben")
KNOWN = tuple(n.casefold() for n in _OTHER)
NOVEL = ("soraya", "lars", "linus", "ria", "freya", "iman", "dario", "tula")


def swap(tokens, name):
    matches = [i for i, w in enumerate(tokens) if w in MENTIONS]
    if len(matches) != 1:
        raise ValueError("Expected a single annotated mention")
    i, = matches
    return (*tokens[:i], name, *tokens[i+1:])


def run():
    histories = capture.schedules()["blind"]
    keys, groups = grade.labels(histories)
    questions = []
    for a, b in groups:
        i = a["missing"]
        k = keys[i]
        if histories[i][-1] != histories[b["missing"]][-1]:
            raise ValueError("Question changed on reversal")
        questions.append(capture.fit.tokens(histories[i][-1], k["source"], k["output"]))
    if Counter(w for seq in questions for w in seq if w in MENTIONS) != Counter(MENTIONS):
        raise ValueError("Missing name annotation")
    policies = capture.policies()
    report = {}
    for name in ("ordered", "repeat", "previous", "blind", *(f"ordered-{s}" for s in capture.fit.SEEDS)):
        panel = policies[name].panel
        vocab = panel.models[0].vocab
        if set(NOVEL).intersection(vocab) or set(KNOWN).difference(vocab):
            raise ValueError("Unexpected vocabulary")
        counts = {k: Counter() for k in ("original", "known", "novel")}
        changes = []
        for seq in questions:
            action = panel(seq).action
            counts["original"][action] += 1
            row = {}
            for group, names in (("known", KNOWN), ("novel", NOVEL)):
                votes = [panel(swap(seq, n)).action for n in names]
                counts[group].update(votes)
                row[group] = votes
            changes.append(row)
        report[name] = dict(original_unknown=sum(n not in vocab for n in MENTIONS),
                            counts=counts, decisions=changes)
    return dict(diagnostic=True, inputs=capture.clause_reference.INPUT,
                known=KNOWN, novel=NOVEL, methods=report)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with capture.prior.fit.plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
