"""Use the original commitment annotations without guessing a property."""
import argparse
from dataclasses import dataclass, replace
import json
from pathlib import Path

import torch

from experiments.owner_choice import plain
from . import opening_fit, verbs_fit as source


ARMS = ("collapsed", "restored", "alone")
ACTS = ("open", "outside", "unused2", "unused3", "unused4")
DIRECTORY = source.fit.ROOT/"speech"


@dataclass(frozen=True)
class Training(source.fit.Example):
    property_act: int = 4


def examples(name):
    if name not in ARMS:
        raise ValueError("Unknown speech supervision")
    old = list(source.examples())
    # Recover affirmative labels by exact correspondence to the paired
    # source, never by a property guess or by reading the sentence.
    pairs = [pair for group in source.fit.commitment.OPENED for pair in source.fit.commitment.pairs(group)]
    flat = [s for pair in pairs for s in pair]
    first = len(old)-len(flat)
    if len(old) != 1000 or len(pairs) != 48 or [r.text for r in old[first:]] != flat:
        raise ValueError("Changed training alignment")
    result = []
    for index, row in enumerate(old):
        if index >= first and (row.kind is not None or row.act != 4):
            raise ValueError("Original property adapter changed")
        direct = row.act in (0, 1)
        if index >= first and name != "collapsed":
            direct = (index-first) % 2 == 0
        result.append(Training(row.text, 0 if direct else 1, row.kind, row.supervised,
                               row.first_person, row.act))
    return result


def render(row, rng, *, pointers):
    original = replace(row, act=row.property_act)
    tokens, positions = opening_fit.render(original, rng, context=True, modifiers=True)
    return tokens, positions if pointers else [source.fit.IGNORE]*len(positions)


def train(directory, name):
    rows = examples(name)
    pointers = name != "alone"
    vocab = source.vocabulary(rows)
    report = source.fit.train(directory, rows, vocab, source.ARM, ACTS, source.ROLES,
                              lambda r, rng: render(r, rng, pointers=pointers))
    return dict(**report, name=name, pointer_loss=pointers, direct=sum(r.act == 0 for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=ARMS)
    parser.add_argument("directory", type=Path)
    torch.set_num_threads(1)
    with plain.offline():
        args = parser.parse_args()
        print(json.dumps(train(args.directory, args.arm), sort_keys=True, indent=2))
