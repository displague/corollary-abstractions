"""Change only the final-s bit on generated item and modifier positions. See BALANCE.md."""
import argparse
from collections import Counter
from functools import partial
import json
from pathlib import Path
from random import Random

import torch

from experiments.owner_choice import learn, plain
from . import counted_fit as fit


SOURCES = {"project": fit.FOLLOWUP, "joint": "modified"}
DIRECTORY = fit.fit.ROOT/"balanced"
RENDER = partial(fit.render, modifiers=True, balanced=True)


def verify_render(rows, vocab):
    # Paired sample, independent of the optimizer. Verify the actual encoder,
    # including count, capitalization, unknown IDs and padding.
    left, right = Random(801), Random(801)
    counts = Counter()
    for _ in range(4):
        for row in rows:
            if row.head:
                continue
            a, positions = fit.render(row, left, modifiers=True)
            b, target = RENDER(row, right)
            unmodified, original = fit.render(row, Random(0), modifiers=False)
            count = len(b)-len(unmodified)
            end = target[2]
            start = end-count-1
            ids, flags = learn.encode(a, vocab, "words")
            ids2, flags2 = learn.encode(b, vocab, "words")
            if (positions != target or left.getstate() != right.getstate()
                    or ids != ids2 or count not in (0, 1, 2) or start != original[2]-1
                    or a[:start]+a[end:] != b[:start]+b[end:]
                    or any(a[j][:-1] != b[j][:-1] or flags[j+1][0] != flags2[j+1][0]
                           for j in range(start, end))):
                raise ValueError("Unmatched training draws")
            counts["".join(str(x[1]) for x in flags2[start+1:end+1])] += 1
    return dict(sorted(counts.items()))


def train(directory, name):
    rows, stats = fit.examples(SOURCES[name])
    vocab = fit.vocabulary()
    check = verify_render(rows, vocab)
    receipt = fit.fit.train(directory, rows, vocab, ("words",), fit.ACTS, fit.ROLES, RENDER)
    return dict(condition=name, ewt=stats, flags=check, **receipt)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", choices=SOURCES)
    ap.add_argument("directory", type=Path)
    args = ap.parse_args()
    torch.set_num_threads(1)
    with plain.offline():
        print(json.dumps(train(args.directory, args.name), sort_keys=True, indent=2))
