"""Train only on the prior examples, with a factorial change to rendering."""
import argparse
from functools import partial
import json
from pathlib import Path
import string

import torch

from experiments.owner_choice import learn, plain
from . import verbs_fit as source


ARMS = {"context": (True, False), "modifiers": (False, True), "joint": (True, True)}
DIRECTORY = source.fit.ROOT/"opening-frames"
# Alternative assertion contexts for the direct, fully labelled observations.
# Do not attach an endorsement to a reported, hypothetical or denied quantity.
WRAPPERS = (
    ("I can confirm that", ""), ("I've verified that", ""),
    ("I checked and found that", ""), ("I also observed that", ""),
    ("I checked it myself .", ""), ("I know that", ""),
    ("", "I checked this myself ."), ("", "I stand by that figure ."),
    ("", "I have verified this ."), ("", "I confirmed it ."),
)
DISTANCE = ("", "", "personally", "already", "at first", "in fact", "also", "just", "fully", "eventually")


def render(row, rng, *, context, modifiers):
    tokens, positions = source.render(row, rng)
    if not (context or modifiers):
        return tokens, positions
    # Insert before a labelled position. Existing labels follow the token
    # they marked even when several independent insertions precede them.
    def insert(index, words):
        if len(tokens)+len(words) < learn.WIDTH:
            tokens[index:index] = words
            for j, pos in enumerate(positions):
                if pos > index:
                    positions[j] += len(words)

    if context:
        if row.act in (0, 1) and row.supervised == source.ROLES and rng.random() < .70:
            prefix, suffix = rng.choice(WRAPPERS)
            lead = learn.tokenize(prefix)
            if (prefix.endswith("that") and len(tokens)+len(lead) < learn.WIDTH
                    and tokens[0] != "I" and not row.text.startswith("{")):
                tokens[0] = tokens[0].lower()
            insert(0, lead)
            insert(len(tokens), learn.tokenize(suffix))
        elif row.act in (2, 3):
            for j in (2, 3):
                insert(positions[j]-1, learn.tokenize(rng.choice(DISTANCE)))
    if modifiers and positions[1] > 0:
        count = rng.choice((0, 1, 1, 2))
        words = ["".join(rng.choices(string.ascii_lowercase, k=6)) for _ in range(count)]
        insert(positions[1]-1, words)
    return tokens, positions


def train(directory, name):
    context, modifiers = ARMS[name]
    rows = list(source.examples())
    return dict(arm=name, context=context, modifiers=modifiers,
                **source.fit.train(directory, rows, source.vocabulary(rows), source.ARM,
                                   source.ACTS, source.ROLES,
                                   partial(render, context=context, modifiers=modifiers)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=ARMS)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        print(json.dumps(train(args.directory, args.name), sort_keys=True, indent=2))
