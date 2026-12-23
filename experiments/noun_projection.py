"""Supplied-span diagnostic, never used by Chat. See NOUN-PROJECTION.md."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))

import count_source_score as source
import boundary_counts
from inventory_loss import noun_facts
from inventory_score import pinned
from owner_choice import plain


METHODS = ("whole", "first", "last", "suffix", "supplied")
# Privileged annotations tied to positions in the second writer. No runtime map.
UNITS = {
    (1, "target", 0): "cutlery",
    (5, "target", 1): "clothing",
    (8, "target", 1): "fruit",
    (12, "target", 1): "bars",
    (12, "item", 1): "bars",
    (12, "item", 3): "bar",
    (12, "item", 5): "bars",
}
PROBES = "a10a8ab2feab2e30ed6f64eb987b6c8d1af902316a2e642540b61f3a24767e11"


def project(term, mode, index, supplied=None):
    words = term.split()
    if mode == "first":
        return words[0]
    if mode == "supplied":
        if supplied and supplied not in words:
            raise ValueError("Unquoted annotation")
        return term if index.known(term) else supplied or words[-1]
    return boundary_counts.project(term, mode, index)


def compare(rows, index, method, target_method, annotations):
    outcomes = []
    for i, row in enumerate(rows):
        target, items = row["proposal"]
        scene = i//2+1
        query = project(target, target_method, index, annotations.get((scene, "target", i % 2)))
        lookups = [project(item, method, index, annotations.get((scene, "item", j)))
                   for j, (_, item) in enumerate(items)]
        missing = [s for s in [query, *lookups] if not index.known(s)]
        intended = row["included"]
        included = [bool(index.path(item, query)) for item in lookups]
        def total(mask):
            return sum(n for (n, _), keep in zip(items, mask, strict=True) if keep)

        predicted = total(included) if not missing and any(included) else None
        result = ("unknown" if predicted is None else "wrong" if predicted != total(intended)
                  else "accident" if included != intended else "matched")
        outcomes.append(dict(source=target, query=query, terms=[item for _, item in items],
                             lookups=lookups, missing=missing, included=included, predicted=predicted,
                             outcome=result))
    codes = "".join(dict(matched="+", accident="a", wrong="-", unknown="?")[r["outcome"]]
                    for r in outcomes)
    return dict(codes=codes, right=codes.count("+")+codes.count("a"),
                wrong=codes.count("-"), no_answer=codes.count("?"), exact=codes.count("+"),
                pairs=sum(codes[i:i+2] == "++" for i in range(0, len(codes), 2)),
                paths=outcomes)


def grid(rows, index, annotations):
    table, detail = {}, {}
    for item in METHODS:
        table[item] = {}
        for target in METHODS:
            summary = compare(rows, index, item, target, annotations)
            paths = summary.pop("paths")
            table[item][target] = summary
            if item == target:
                detail[item] = paths
    return dict(grid=table, detail=detail, ceiling=source.ceiling(rows, index))


def counterexamples(rows, index):
    if (len(rows) < 24 or len(set(r["item"] for r in rows)) != len(rows)
            or any(type(r["member"]) is not bool or len(r["item"].split()) < 2
                   or not r["category"].strip() for r in rows)
            or any(sum(r["member"] is status for r in rows) < 12 for status in (True, False))):
        raise ValueError("Incomplete independent probe")
    outputs = {}
    for method in METHODS[:-1]:
        reads = []
        for row in rows:
            term = project(row["item"], method, index)
            path = index.path(term, row["category"])
            reads.append(dict(lookup=term, path=path,
                              outcome=("yes" if row["member"] else "wrong") if path else "abstained"))
        outputs[method] = dict(counts=dict(Counter(r["outcome"] for r in reads)), rows=reads)
    return outputs


def run(lists_only=False):
    index = noun_facts.load()
    old = source.old
    _, first = old.labels(old.fresh.rows(), pinned("inventory_context_keys.json", old.KEY))
    _, second = source.key(pinned("count_source_blind.json", source.INPUT),
                           pinned("count_source_keys.json", source.KEY))
    result = dict(first=grid(first, index, {}), second=grid(second, index, UNITS))
    if not lists_only:
        result["compounds"] = counterexamples(pinned("noun_compounds.json", PROBES), index)
        result["probe_sha256"] = PROBES
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lists-only", action="store_true")
    args = parser.parse_args()
    with plain.offline():
        print(json.dumps(run(args.lists_only), indent=2, sort_keys=True))
