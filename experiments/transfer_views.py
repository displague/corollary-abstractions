"""A controlled noise experiment downstream of two exact, fixed extractors."""
from hashlib import sha256
from itertools import product
import json
from math import log, prod
import random
import re

import torch

from paired_episodes import PAIRINGS, episodes, falling_channel

RELIABILITY = {"text": (.85, .75, .69, .58), "sensor": (.58, .69, .85, .75)}
BUDGETS = (0, 8, 32, 128)
NOUNS = re.compile(r"\b(mass|speed)\b", re.I)


def mention(text, followup):
    """On this generator each follow-up withdraws its one named input."""
    names = NOUNS.findall(text.lower())
    ref = NOUNS.findall(followup.lower())
    if len(names) != 2 or len(set(names)) != 2 or len(ref) != 1:
        raise ValueError("expected two mentions, then a single reference")
    return names.index(ref[0])


def noisy_reports(answer, reliability, rng):
    return [1. if (rng.random() < p) == bool(answer) else -1. for p in reliability]


def likelihood(x, view):
    weights = torch.tensor([log(p / (1-p)) for p in RELIABILITY[view]])
    return ((x @ weights) > 0).long()


def expected_accuracy(predict, view):
    """Integrate over both true labels and all 16 reports, with equal priors."""
    signs = list(product((-1., 1.), repeat=4))
    labels = predict(torch.tensor(signs)).tolist()
    return sum(.5 * prod(p if (s > 0) == bool(label) else 1-p
                         for s, p in zip(pattern, RELIABILITY[view], strict=True))
               for pattern, label in zip(signs, labels, strict=True))


def partition(rows):
    """Keep donors, siblings and both bodies together, then shuffle complete pairs."""
    def block(row):
        return row.order, row.channels

    # Reserve eight blocks in four pairs, keeping both gains together.
    rng = random.Random(73)
    blocks = sorted({block(row) for row in rows})
    rng.shuffle(blocks)
    held = set(blocks[:4])
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(row.pair_id, []).append(i)
    pairs = list(groups.values())
    rng.shuffle(pairs)
    target, source = [], []
    for a, b in pairs:
        (target if block(rows[a]) in held else source).extend((a, b))
    if (len(target), len(source)) != (128, 256):
        raise ValueError("unexpected training split")
    return target, source


def dataset(seed):
    rows = list(episodes("train"))
    test = list(episodes("test"))
    target, source = partition(rows)
    gold = torch.tensor([row.retract for row in rows + test])
    rng = random.Random(seed)
    inputs = {k: [] for k in RELIABILITY}
    for row in rows + test:
        votes = dict(text=mention(row.text, row.followup),
                     sensor=falling_channel(row.observations(2), row.trace_order))
        for view, p in RELIABILITY.items():
            inputs[view].append(noisy_reports(votes[view], p, rng))
    text, sensor = torch.tensor(inputs["text"]), torch.tensor(inputs["sensor"])
    index = {row.episode_id: i for i, row in enumerate(rows)}
    views = {}
    for pairing in PAIRINGS:
        shuffled = list(episodes("train", pairing))
        if [r.episode_id for r in rows] != [r.episode_id for r in shuffled]:
            raise ValueError("pairing order changed")
        if {shuffled[i].trace_id for i in source} - {rows[i].episode_id for i in source}:
            raise ValueError("donor crossed a supervision boundary")
        # The full observation including its measurement noise travels together.
        donor = [index[r.trace_id] for r in shuffled]
        if pairing == "shuffled" and sorted(donor[i] for i in source) != sorted(source):
            raise ValueError("shuffling changed the marginal distribution")
        views[pairing] = {"text": text, "sensor": torch.cat([sensor[donor], sensor[len(rows):]])}
    families = [row.family for row in test]
    encoded = [target, source, gold.tolist(), families,
               [[row.episode_id, row.text, row.followup, row.trace, row.trace_order]
                for row in rows + test],
               {k: {v: x.tolist() for v, x in d.items()} for k, d in views.items()}]
    digest = sha256(json.dumps(encoded, sort_keys=True).encode()).hexdigest()
    return views, gold, target, source, families, digest


def family_scores(guess, gold, families):
    right = (guess == gold).tolist()
    return [sum(ok for family, ok in zip(families, right, strict=True) if family == f)
            for f in sorted(set(families))]


def controls(view, inputs, gold, families):
    best = max(range(4), key=RELIABILITY[view].__getitem__)
    return {k: family_scores(pred, gold, families) for k, pred in {
        "majority": (inputs.sum(1) > 0).long(),
        "best_single": (inputs[:, best] > 0).long(),
        "likelihood": likelihood(inputs, view),
    }.items()}
