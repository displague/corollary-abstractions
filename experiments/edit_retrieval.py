"""Transfer one stored training reading without fitting any weights. See ADR 0043."""

import argparse
from array import array
from collections import Counter, defaultdict
import hashlib
import json
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

import numpy as np
import torch

from claim_reader import Panel as Claims
from concept_reader import Composed
from edit_trial import (BASE, CASES, DIRECTORY, REPORT, ROOT, SEEDS, audit, digest, evaluate,
                        factory, targets)
from object_roles import Complete
from object_veto import Guarded
from owned import Reading, request
from owner_reader import CLASSES, encode, load
from owner_trial import Partial
from relation_reader import Panel as Rules
from relation_trial import state
from train_edits import training
from train_owners import examples, replay

OUTPUT = ROOT/"edit_retrieval.json"


def sequence(turn, vocab, *, case=True):
    ids, suffix, caps = encode(turn, vocab)
    return tuple(4*i + 2*s + (c if case else 0)
                 for i, s, c in zip(ids, suffix, caps, strict=True) if i)


def grams(seq):
    return {seq[i:i+n] for n in (1, 2, 3) for i in range(len(seq)-n+1)}


def align(src, dst):
    """Map source positions to the query. Prefer a diagonal, then a deletion."""
    d = [list(range(len(dst)+1))]
    for i, old in enumerate(src, 1):
        row = [i]
        for j, new in enumerate(dst, 1):
            row.append(min(d[i-1][j-1]+(old != new), d[i-1][j]+1, row[j-1]+1))
        d.append(row)
    i, j = len(src), len(dst)
    mapping = {}
    while i and j:
        if d[i][j] == d[i-1][j-1]+(src[i-1] != dst[j-1]):
            mapping[i-1] = j-1
            i, j = i-1, j-1
        elif d[i][j] == d[i-1][j]+1:
            i -= 1
        else:
            j -= 1
    return mapping


class Retrieval:
    def __init__(self, data, vocab):
        self.vocab = vocab
        self.entries = []
        lists = defaultdict(lambda: array("i"))
        sizes = []
        for i, (t, label) in enumerate(data.items()):
            seq = sequence(t, vocab)
            keys = grams(seq)
            self.entries.append((seq, label))
            sizes.append(len(keys))
            for key in keys:
                lists[key].append(i)
        self.sizes = np.array(sizes, dtype=np.int32)
        self.postings = {k: np.asarray(v, dtype=np.int32) for k, v in lists.items()}

    def nearest(self, seq):
        keys = grams(seq)
        counts = np.zeros(len(self.entries), dtype=np.int32)
        for key in keys:
            # Each gram occurs at most once per entry.
            if key in self.postings:
                counts[self.postings[key]] += 1
        return int(np.argmax((2*counts)/(len(keys)+self.sizes)))

    def classify(self, turn):
        seq = sequence(turn, self.vocab)
        stored, y = self.entries[self.nearest(seq)]
        label = CLASSES[y[0]]
        if label is None:
            return "other"
        positions = align(stored, seq)
        if any(i >= 0 and i not in positions for i in y[1:]):
            return None
        return Reading(*label, *(positions[i] if i >= 0 else -1 for i in y[1:]))


def matches(groups, vocab, data):
    seen = {sequence(t, vocab, case=False) for t in data}
    return {(g, i, j) for g, cases in groups.items() for i, c in enumerate(cases)
            for j, f in enumerate(targets(c)) if sequence(request(f.text), vocab, case=False) in seen}


def unseen(groups, excluded, panels):
    totals = Counter()
    for g, cases in groups.items():
        for i, c in enumerate(cases):
            for j in range(2, 7):
                if (g, i, j) in excluded:
                    continue
                totals["interventions"] += 1
                totals["edits"] += j == 2
                for name, panel in panels.items():
                    row = panel[g]["rows"][i][j-2]["intervention"]
                    totals[name+"_exact"] += row["exact"]
                    totals[name+"_edits"] += j == 2 and row["exact"]
    return dict(totals)


@torch.inference_mode()
def run():
    parent = json.loads(REPORT.read_bytes())
    for path, sha in parent["hashes"].items():
        if digest(ROOT/path) != sha:
            raise ValueError("Checkpoint mismatch")
    text = CASES.read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest() != parent["cases_sha256_lf"]:
        raise ValueError("Changed cases")
    groups = json.loads(text)
    if audit(groups) != parent["baselines"]:
        raise ValueError("Changed baselines")
    prior_vocab = load(BASE, "replay", SEEDS[0]).vocab
    vocab = load(DIRECTORY, "contrast", SEEDS[0]).vocab
    if any(load(DIRECTORY, arm, s).vocab != vocab for arm in ("marginal", "contrast") for s in SEEDS):
        raise ValueError("Different new vocabularies")
    earlier = matches(groups, prior_vocab, replay(examples()))
    data = training()
    added = matches(groups, vocab, data)
    for name, hits in (("replay", earlier), ("contrast", added)):
        if len(hits) != parent["overlap"][name]["masked"]:
            raise ValueError("Masking disagrees with original study")
    start = perf_counter()
    model = Retrieval(data, vocab)
    print(len(model.entries), "entries,", len(model.postings), "grams, index seconds",
          round(perf_counter()-start, 2), flush=True)
    del data
    base = Composed(ROOT/"concept-readers", "replay")
    rules = Rules(ROOT/"grammar-relations")
    guard = Guarded(ROOT/"object-readers")
    claims = Claims(ROOT/"claim-pairs")
    nets = [m for p in (base, rules, guard, claims) for m in p.models]
    before = [state(m) for m in nets]
    prior = dict(concepts=base, relations=rules, objects=Complete(guard), claims=claims)
    make = factory(prior, model)
    full = evaluate(make, model, groups, retain=True)
    partial = Partial(model, ("assert", "ask"))
    established = evaluate(factory(prior, partial), partial, groups, retain=False)
    panels = {k: parent["scores"][k]["full"] for k in ("replay", "contrast", "marginal")}
    novel = unseen(groups, earlier | added, dict(retrieval=full, **panels))
    print(novel, flush=True)
    times = []
    for cases in groups.values():
        for c in cases:
            chat = make()
            for text in c["turns"][:3]+c["turns"][7:]:
                start = perf_counter()
                chat.reply(text)
                times.append(1000*(perf_counter()-start))
    print("warm p95 ms", round(quantiles(times, n=20, method="inclusive")[-1], 2))
    if before != [state(m) for m in nets]:
        raise AssertionError("Parameters changed")
    return dict(parent_sha256_lf=hashlib.sha256(REPORT.read_text(encoding="utf-8").encode()).hexdigest(),
                hits=dict(replay=sorted(earlier), contrast=sorted(added)), novel=novel,
                full=full, established=established)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    with patch("socket.socket.connect", side_effect=AssertionError("Network")), \
            patch("local_dialogue.request", side_effect=AssertionError("Local generation")), \
            patch("torch.Tensor.backward", side_effect=AssertionError("Training")):
        result = run()
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":"))+"\n"
    if args.write:
        with OUTPUT.open("xb") as out:
            out.write(encoded.encode())
    elif OUTPUT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Changed retrieval comparison")


if __name__ == "__main__":
    main()
