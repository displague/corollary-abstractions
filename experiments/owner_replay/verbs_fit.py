"""Teach mention addresses, keeping the two judgments out of the vocabulary."""
from collections import Counter
import argparse
import json
from pathlib import Path
import string

import torch

from experiments.owner_choice import learn, plain
from . import live, observer_fit as fit


SOURCES = {"verbs_lesson.json": "482a4d65a0e20c977c3ef1cbf9781518c9e9936750beff1c7ef589b4714673ec",
           "verbs_accounts.json": "1609dbd7f46c2b3c3754cb008d71651f9e5f2a497ee2625c2bc3e0ef649574a2"}
ROLES = ("owner", "box", "mine", "theirs")
ACTS = ("now", "limit", "review_now", "review_limit", "other")
ARM = ("words",)
DIRECTORY = fit.ROOT/"judgments"
FIELDS = (*ROLES, "items", "judge", "n", "observer", "listener", "item")


def examples():
    for file, pin in SOURCES.items():
        rows = live.read(file, pin)
        groups = Counter((r["kind"], r["review"]) for r in rows)
        if len({r["text"] for r in rows}) != 80 or groups != {
                (k, v): 20 for k in ("now", "limit") for v in (True, False)}:
            raise ValueError("Unbalanced reviews")
        for row in rows:
            text = row["text"]
            fields = [k for _, k, _, _ in string.Formatter().parse(text) if k]
            targets = ["owner", "box", "n", "items"]
            if row["review"]:
                targets.extend(("mine", "theirs", "judge"))
            if sorted(fields) != sorted(targets):
                raise ValueError("Missing argument")
            act = ACTS.index(("review_" if row["review"] else "") + row["kind"])
            yield fit.Example(text, act, row["kind"], ROLES)
    for row in fit.examples():
        if row.act == 0 and row.kind in ("now", "limit"):
            act = ACTS.index(row.kind)
        else:
            act = 4
        roles = tuple(r for r in ROLES[:2] if r in row.supervised)
        yield fit.Example(row.text, act, row.kind, roles+ROLES[2:])


def vocabulary(rows):
    blank = dict.fromkeys(FIELDS, "")
    counts = Counter(t.casefold() for r in rows for t in learn.tokenize(r.text.format(**blank))
                     if not t.isdecimal())
    words = sorted(counts, key=lambda t: (-counts[t], t))[:154]
    if len(words) != 154:
        raise ValueError("Unexpected vocabulary size")
    return {s: i for i, s in enumerate(words, 4)}


def render(row, rng):
    fields = {key: "".join(rng.choices(string.ascii_lowercase, k=8)) for key in FIELDS}
    for name in ("owner", "judge", "observer", "listener"):
        fields[name] = fields[name].title()
    for name in ("item", "items"):
        fields[name] += "s"
    fields["n"] = str(rng.randint(2, 99))
    tokens = learn.tokenize(row.text.format(**fields))
    if not 0 < len(tokens) < learn.WIDTH:
        raise ValueError(f"Would truncate training line {row.text}")
    positions = [fit.IGNORE if r not in row.supervised else
                 tokens.index(fields[r])+1 if "{"+r+"}" in row.text else 0 for r in ROLES]
    return tokens, positions


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    torch.set_num_threads(1)
    with plain.offline():
        training = list(examples())
        print(json.dumps(fit.train(parser.parse_args().directory, training, vocabulary(training),
                                   ARM, ACTS, ROLES, render), sort_keys=True, indent=2))
