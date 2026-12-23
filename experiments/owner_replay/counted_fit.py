"""Fit separate positions for the counted item and its container. See COUNTED.md."""
import argparse
from dataclasses import dataclass
from functools import partial
import json
from pathlib import Path
from random import Random
import string

import torch

from experiments.owner_choice import learn, plain
from . import live, observer_fit as fit, scope_fit, verbs_fit


ARMS = ("project", "ewt", "joint", "modified")
FOLLOWUP = "project_modified"
ROLES = ("owner", "box", "item", "n")
# The fixed native ABI has five act outputs. Only the first two are supervised.
ACTS = ("now", "limit", "unused2", "unused3", "unused4")
DIRECTORY = fit.ROOT/"counted"


@dataclass(frozen=True)
class Sample:
    text: str | tuple[str, ...]
    act: int
    supervised: tuple[str, ...]
    head: int = 0


def project():
    rows = []
    for name, pin in {**fit.SOURCES, **verbs_fit.SOURCES}.items():
        for row in live.read(name, pin):
            pattern = row["text"].replace("{items}", "{item}")
            args = [key for _, key, _, _ in string.Formatter().parse(pattern) if key]
            if any(args.count(k) != 1 for k in ROLES) or row["kind"] not in ACTS[:2]:
                raise ValueError("Incomplete role or kind")
            rows.append(Sample(pattern, ACTS.index(row["kind"]), ROLES))
    if len(rows) != 320:
        raise ValueError("Unexpected training roster")
    return rows


def external():
    from . import counted_ud
    pairs, stats = counted_ud.load("train")
    return [Sample(tokens, fit.IGNORE, ROLES[2:], head) for tokens, head in pairs], stats


def examples(name):
    if name not in (*ARMS, FOLLOWUP):
        raise ValueError("Unknown arm")
    rows, stats = ([], {}) if name in ("project", FOLLOWUP) else external()
    return (project() if name != "ewt" else []) + rows, stats


def vocabulary():
    return scope_fit.vocabulary(scope_fit.examples())


def render(row, rng, *, modifiers, balanced=False):
    if row.head:
        tokens = row.text
        amount, = [i for i, t in enumerate(tokens, 1) if t.isdecimal()]
        if not 1 <= row.head <= len(tokens) or not tokens[row.head-1].isalpha():
            raise ValueError("Bad counted word address")
        return tokens, [fit.IGNORE, fit.IGNORE, row.head, amount]

    names = {key: "".join(rng.choices(string.ascii_lowercase, k=8)) for key in verbs_fit.FIELDS}
    for key in ("owner", "observer", "listener", "judge"):
        names[key] = names[key].title()
    names["item"] += "s"
    names["n"] = str(rng.randint(2, 99))
    tokens = learn.tokenize(row.text.format(**names))
    if any(tokens.count(names[k]) != 1 for k in ROLES) or len(tokens) >= learn.WIDTH:
        raise ValueError("Missing or truncated training role")
    if modifiers:
        # All project placeholders were canonicalized to {item}. The unused
        # independent {items} draw lets joint and modified share the main RNG.
        extra = Random(names["items"])
        i = tokens.index(names["item"])
        count = min(extra.randrange(3), learn.WIDTH-1-len(tokens))
        tokens[i:i] = ["".join(extra.choices(string.ascii_lowercase, k=6)) for _ in range(count)]
    positions = [tokens.index(names[k])+1 for k in ROLES]
    if balanced:
        if not modifiers:
            raise ValueError("Balanced training requires the paired modifier renderer")
        endings = Random("suffix:" + names["items"])
        for j in range(i, i+count+1):
            tokens[j] = tokens[j][:-1] + ("s" if endings.getrandbits(1) else "x")
    return tokens, positions


def train(directory, name):
    rows, stats = examples(name)
    renderer = partial(render, modifiers=name in ("modified", FOLLOWUP))
    receipt = fit.train(directory, rows, vocabulary(), ("words",), ACTS, ROLES, renderer)
    return dict(arm=name, ewt=stats, **receipt)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", choices=(*ARMS, FOLLOWUP))
    ap.add_argument("directory", type=Path)
    args = ap.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        print(json.dumps(train(args.directory, args.name), sort_keys=True, indent=2))
