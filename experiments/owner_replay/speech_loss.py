"""Count what directness evidence is lost before the opening decision."""
from collections import Counter
import json
import sys
from unittest.mock import patch

import torch

from experiments.owner_choice import learn, plain
from . import observer_loss, observer_model, speech


def representations(factory, tokens):
    previous = factory.base.joint
    sparse = previous.prior.sparse
    ids = learn.encode(tokens, previous.panel.vocab, "words")
    if ids != learn.encode(tokens, factory.panel.vocab, "words"):
        raise ValueError("Speech features changed")
    sparse_input = {k: n for k, n in observer_model.features(tokens).items() if k in sparse.w}
    lookup = [previous.dictionary.score(t.casefold(), "minilm") for t in tokens]
    return dict(words=ids, sparse=sparse_input, dictionary=lookup)


def readers(factory):
    return {**factory.panels, **factory.singles}


def decide(factory, tokens):
    joint = factory.base.joint
    original = joint.panel(tokens)
    # Isolated votes only. The actual guarded read attempt is scored from
    # the trace, including the original speaker and review restrictions.
    return dict(items=original.act in ("now", "limit"),
                sparse=joint.prior.sparse.scores(tokens)[1] == "assert", always=True,
                **{k: v(tokens).act == "open" for k, v in readers(factory).items()})


def contrast(factory, left, right):
    a, b = learn.tokenize(left), learn.tokenize(right)
    u, v = representations(factory, a), representations(factory, b)
    different = {k: u[k] != v[k] for k in u}
    x, y = decide(factory, a), decide(factory, b)
    changes = {k: x[k] != y[k] for k in x}
    for k in x:
        if changes[k] and not different["sparse" if k == "sparse" else "words"]:
            raise ValueError("Different decisions on identical features")
    return dict(inputs=different, changed=changes, first=x, second=y)


def run():
    factory = speech.Factory()
    rows = []
    for subject in ("I", "Pavel"):
        for pair in observer_loss.CONTRASTS:
            lines = [f"{subject} {verb} that Tara's lufel holds 25 pins." for verb in pair]
            rows.append(dict(subject=subject, verbs=pair, **contrast(factory, *lines)))
    counts = {}
    for key in ("inputs", "changed"):
        c = Counter()
        for r in rows:
            c.update(r[key])
        counts[key] = dict(c)
    return dict(pairs=rows, total=len(rows), counts=counts, pins=speech.PINS)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]), plain.offline(), torch.inference_mode():
        print(json.dumps(run(), indent=2, sort_keys=True))
