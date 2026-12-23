"""Probe frozen counted pointers on supplied spans only. See HEADS.md."""
from collections import defaultdict
from dataclasses import dataclass
import json
import sys
from time import perf_counter_ns
from unittest.mock import patch

import torch

from experiments import noun_facts
from experiments.owner_choice import learn, plain
from . import counted_panels as panels, counted_score as base, observer_model, observer_vote, scope_native


# Annotations for the later writer only. (Scene ID, zero-based item) -> one-based token.
SOAP_HEADS = {(12, 1): 2, (12, 3): 2, (12, 5): 2}


@dataclass(frozen=True)
class Mention:
    scene: int
    tokens: tuple[str, ...]
    targets: tuple[str, str]
    slot: int
    head: int


def mentions(keys, heads):
    """Each validated item belongs to a scene, irrespective of question order."""
    result = []
    for key in keys:
        for i, (n, phrase, slot) in enumerate(key["items"]):
            tokens = tuple(learn.tokenize(f"{n} {phrase}"))
            if (tokens != (str(n), *phrase.split()) or not 2 <= len(tokens) < learn.WIDTH
                    or not all(w.isalpha() for w in tokens[1:]) or base.amount(tokens) != 1):
                raise ValueError("Expected a numeral followed by the intact noun phrase")
            head = heads.get((key["id"], i), len(tokens))
            if not 2 <= head <= len(tokens):
                raise ValueError("Head outside the supplied phrase")
            result.append(Mention(key["id"], tokens, tuple(key["targets"]), slot, head))
    return result


def writers():
    # ADR 0133's scripts use sibling imports. Validate both complete keys before
    # removing controls, then consume the item lists instead of the doubled proposals.
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]):
        import count_source_score as score
    old = score.old
    a = old.pinned("inventory_context_keys.json", old.KEY)
    b = old.pinned("count_source_keys.json", score.KEY)
    old.labels(old.fresh.rows(), a)
    score.key(old.pinned("count_source_blind.json", score.INPUT), b)
    return {"opened": (old.fresh.INPUTS, old.KEY, mentions(a[:16], {})),
            "fresh": (score.INPUT, score.KEY, mentions(b[:12], SOAP_HEADS))}


def encoding_stats(rows, vocab):
    """Count distinct inputs, splitting repeats by agreement on the desired address."""
    groups = defaultdict(list)
    for row in rows:
        groups[learn.encode(row.tokens, vocab, "words")].append(row.head)
    return dict(distinct=len(groups), singleton=sum(len(g) == 1 for g in groups.values()),
                repeated_same_head=sum(len(g) > 1 and len(set(g)) == 1 for g in groups.values()),
                conflicting_heads=sum(len(set(g)) > 1 for g in groups.values()))


def questions(hits):
    pairs = sum(a and b for a, b in zip(hits[::2], hits[1::2], strict=True))
    return dict(total=len(hits), supported=sum(hits), pairs=pairs, codes="".join("+" if h else "." for h in hits))


def lookup(rows, terms, index, correct=None):
    """An unknown term cannot serve as evidence of exclusion."""
    intended = other = exact = missing = 0
    hits = []
    scenes = {}
    for row, term in zip(rows, terms, strict=True):
        known = bool(term and index.known(term))
        missing += not known
        paths = [known and bool(index.path(term, target)) for target in row.targets]
        intended += paths[row.slot]
        hits.append(paths[row.slot])
        other += paths[1-row.slot]
        matched = [known and index.known(target) and hit == (j == row.slot)
                   for j, (target, hit) in enumerate(zip(row.targets, paths, strict=True))]
        exact += all(matched)
        flags = scenes.setdefault(row.scene, [True, True])
        for j, ok in enumerate(matched):
            flags[j] &= ok
    result = dict(intended=intended, other=other, exact=exact, missing=missing,
                  questions=questions([ok for flags in scenes.values() for ok in flags]))
    if correct is not None:
        failed = {r.scene for r, hit in zip(rows, correct, strict=True) if not hit}
        result["with_heads"] = questions([ok and s not in failed for s, flags in scenes.items() for ok in flags])
        result["intended_with_head"] = sum(a and b for a, b in zip(hits, correct, strict=True))
    return result


def grade(rows, addresses, index):
    correct = [p == r.head for r, p in zip(rows, addresses, strict=True)]
    hits = [hit if p else None for p, hit in zip(addresses, correct, strict=True)]
    # Position 1 (the quantity) is a wrong guess, never a noun lookup.
    terms = [r.tokens[p-1] if p and p > 1 else None for r, p in zip(rows, addresses, strict=True)]
    multi = [v for r, v in zip(rows, hits, strict=True) if len(r.tokens) > 2]
    return dict(addresses=addresses, head=base.count(hits), multiword=base.count(multi),
                zero=addresses.count(0), missing=addresses.count(None),
                lookup=lookup(rows, terms, index, correct))


def controls(rows, index):
    with patch.object(sys, "path", [str(learn.ROOT), *sys.path]):
        from count_source import noun
    tokens = [r.tokens for r in rows]
    ends = [noun(t, 1, len(t), index) for t in tokens]
    positions = dict(first=[2]*len(rows), last=list(map(len, tokens)), prefix_end=ends,
                     labeled=[r.head for r in rows])
    methods = {name: grade(rows, ids, index) for name, ids in positions.items()}
    prefix = [" ".join(t[1:end]) if end else None for t, end in zip(tokens, ends, strict=True)]
    return dict(methods=methods, full=lookup(rows, [" ".join(t[1:]) for t in tokens], index),
                prefix=lookup(rows, prefix, index))


def evaluate(name, readers, rows, group, index):
    """The readers see only the numeral and item tokens, never the scene or targets."""
    individual, panel = readers
    tokens = [r.tokens for r in rows]
    lines = [" ".join(t) for t in tokens]
    parity = dict(vote=observer_vote.compare(panel, lines))
    methods = group["methods"]
    methods[name] = grade(rows, [panel(t).item for t in tokens], index)
    for seed, model in zip(learn.SEEDS, individual.models, strict=True):
        parity[str(seed)] = scope_native.compare(model, lines)
        single = observer_model.Panel([model.reference], acts=panels.fit.ACTS, reading=panels.Roles)
        methods[f"{name}-{seed}"] = grade(rows, [single(t).item for t in tokens], index)
    group["parity"][name] = parity
    group["timing"][name] = base.benchmark([(t, None) for t in tokens], panel)


def run():
    data = writers()
    start = perf_counter_ns()
    index = noun_facts.load()
    index_ms = (perf_counter_ns()-start)/1e6
    result, setup_ms = {}, {}
    vocab = panels.fit.vocabulary()
    for writer, (inputs, key, rows) in data.items():
        result[writer] = dict(inputs=inputs, key=key, items=len(rows), encoding=encoding_stats(rows, vocab),
                              parity={}, timing={}, **controls(rows, index))
    for name in panels.fit.ARMS:
        start = perf_counter_ns()
        readers = observer_vote.qualify_fits(
            panels.load(name), ("words",), acts=panels.fit.ACTS, reading=panels.Roles)["words"]
        setup_ms[name] = (perf_counter_ns()-start)/1e6
        for writer, (_, _, rows) in data.items():
            evaluate(name, readers, rows, result[writer], index)
    return dict(groups=result, wordnet=noun_facts.SHA256, index_ms=index_ms, setup_ms=setup_ms, pins=panels.PINS)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with plain.offline(), torch.inference_mode():
        print(json.dumps(run(), sort_keys=True, indent=2))
