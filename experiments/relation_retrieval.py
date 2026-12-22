"""Exploratory retrieval control. Never loaded by chat."""

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from unittest.mock import patch

import torch

from concept_reader import Composed
from relation_examples import examples
from relation_reader import DIRECTORY, encode, load
from relation_trial import CASES, paired, score
from relation_types import CONDITIONS, Parse

REPORT = DIRECTORY.parent / "relation_retrieval.json"


def align(a, b):
    """Map unchanged tokens along a minimum edit path, preferring diagonals."""
    costs = [list(range(len(b) + 1))]
    for i, x in enumerate(a, 1):
        prev = costs[-1]
        row = [i]
        for j, y in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j-1] + (x != y)))
        costs.append(row)
    i, j = len(a), len(b)
    matches = {-1: -1}
    while i and j:
        different = a[i-1] != b[j-1]
        if costs[i][j] == costs[i-1][j-1] + different:
            if not different:
                matches[i-1] = j-1
            i, j = i-1, j-1
        elif costs[i][j] == costs[i-1][j] + 1:
            i -= 1
        else:
            j -= 1
    return matches


def grams(tokens):
    # Include the same start token seen by the ordered network.
    return Counter(zip(((2, 0), *tokens), tokens))


class Retrieved:
    def __init__(self, vocab):
        self.vocab = vocab
        self.index = defaultdict(list)
        self.rows = []
        for i, (t, act, a, b, n) in enumerate(examples()):
            u = t.index("pebs") if act in CONDITIONS and "pebs" in t else -1
            tokens = self.key(t)
            self.rows.append((tokens, act, (a, b, n, u)))
            for pair, count in grams(tokens).items():
                self.index[pair].append((i, count))

    def key(self, tokens):
        ids, ends = encode(tokens, self.vocab)
        return tuple(zip(ids[1:len(tokens)+1], ends[1:len(tokens)+1]))

    def classify(self, request):
        return self.closest(self.key(request.tokens))

    @lru_cache(maxsize=512)
    def closest(self, tokens):
        overlaps = Counter()
        for pair, count in grams(tokens).items():
            for i, frequency in self.index[pair]:
                overlaps[i] += min(count, frequency)
        if not overlaps:
            return Parse("pass")
        best = max(overlaps, key=lambda i: (overlaps[i] / (len(self.rows[i][0]) + len(tokens)), -i))
        row, act, pointers = self.rows[best]
        mapping = align(row, tokens)
        if any(p not in mapping for p in pointers):
            return Parse("pass")
        return Parse(act, *(mapping[p] for p in pointers))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--check", action="store_true")
    flags.add_argument("--write", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    groups = json.loads(CASES.read_bytes())
    cases = groups["a"] + groups["b"]
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        reader = Retrieved(load(DIRECTORY, "ordered", 11).vocab)
        base = Composed(DIRECTORY.parent / "concept-readers", "replay")
        report = dict(roles=paired(groups["c"], reader),
                      live=score(cases, base, reader, supplied=False),
                      supplied=score(cases, base, reader, supplied=True))
    for name, trial in report.items():
        print(name, trial["counts"])
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Retrieval predictions changed")


if __name__ == "__main__":
    main()
