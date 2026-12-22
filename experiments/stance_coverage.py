"""Count encoded training contexts of distinguishing words. No fitting or inference."""

import argparse
from collections import Counter
import json

from scope_reader import LABELS
from stance_collisions import OUTPUT, ROOT, models
from train_report_scope import PARTIAL, dataset

REPORT = ROOT/"stance_coverage.json"
DIRECT = "assert/individual/direct"


def label(index):
    if index == PARTIAL:
        return "uncertain/individual/attributed"
    return "/".join(LABELS[index]) if LABELS[index] else "other"


def count(data, vocab, pairs):
    words = {p[role] for p in pairs for role in ("positive", "contrast")}
    known = {vocab[w]: w for w in words if w in vocab}
    rows = {w: Counter() for w in known.values()}
    for (ids, _, _), target in data.items():
        for idx in set(ids).intersection(known):
            rows[known[idx]][label(target[0])] += 1
    scores = {}
    for role in ("positive", "contrast"):
        present = {p[role] for p in pairs if p[role] in rows}
        scores[role] = dict(known=len(present),
                            absent_from_direct=sorted(w for w in present if rows[w][DIRECT] == 0))
    return dict(inputs=len(data), scores=scores, counts=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    hashes, model, _ = models()
    first = json.loads(OUTPUT.read_bytes())
    if hashes != first["hashes"]:
        raise ValueError("Reader dependencies changed")
    vocab = model.models[0].vocab
    _, data = dataset(vocab)
    result = count(data, vocab, first["representation"]["pairs"])
    print(result["inputs"], result["scores"])
    encoded = json.dumps(result, sort_keys=True, indent=2)+"\n"
    if args.write:
        with REPORT.open("xb") as f:
            f.write(encoded.encode())
    elif REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Coverage changed")


if __name__ == "__main__":
    main()
