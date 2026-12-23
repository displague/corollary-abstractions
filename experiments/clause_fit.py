"""Equal-budget allocation training without access to independent text or keys."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch

from owner_choice import plain
import clause_lessons
import portion_fit as fit
import query_lessons


def material():
    previous = list(query_lessons.lessons())
    _, earlier, original = fit.examples(previous)
    additional = list(clause_lessons.lessons())
    vocab, cases, digest = fit.examples(previous+additional)
    if cases[:len(earlier)] != earlier or len(cases) != len(earlier)+len(additional):
        raise ValueError("Different earlier examples")
    pools = defaultdict(list)
    for row in earlier:
        _, action, roles = row
        links = tuple(i for i in roles if i != -100)
        for key in ((action, links), (action, len(links)), (action,)):
            pools[key].append(row)
    rng = Random(817)
    counts = Counter()
    repeated = list(earlier)
    for _, action, roles in cases[len(earlier):]:
        links = tuple(i for i in roles if i != -100)
        for kind, key in (("links", (action, links)), ("arity", (action, len(links))),
                          ("action", (action,))):
            if pools[key]:
                repeated.append(rng.choice(pools[key]))
                counts[kind] += 1
                break
        else:
            raise ValueError("Missing control action")
    return vocab, cases, repeated, dict(previous=original, inputs=digest,
                                        added=len(additional), matched=dict(counts))


def train(folder):
    start = perf_counter()
    vocab, cases, control, source = material()
    folder.mkdir(parents=True, exist_ok=False)
    return fit.train_panels(folder, vocab, cases, source, start, repeat=control)


if __name__ == "__main__":
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with plain.offline():
        print(json.dumps(train(Path(sys.argv[1])), sort_keys=True, indent=2))
