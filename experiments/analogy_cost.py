"""Bounded nearest-authored comparison. No import or patch from the release gate."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from time import perf_counter, process_time
from types import SimpleNamespace

if __package__:
    from . import corpus_analogy_split as cas
else:
    import corpus_analogy_split as cas


def nearest(query, pairs, distance=cas._edit):
    """Minimize (character distance, rendering), preserving the first tied entry."""
    for pair in pairs:
        if pair[0] == query:
            return pair  # zero distance, and identical strings have the same key

    # One real edit distance gives an upper bound. A length gap gives a
    # lower bound. Equality must survive for the lexicographic tie-break.
    n = len(query)
    seed = min(pairs, key=lambda p: abs(n - len(p[0])))
    bound = distance(query, seed[0])
    eligible = (p for p in pairs if abs(n - len(p[0])) <= bound)
    return min(eligible, key=lambda p: (
        bound if p is seed else distance(query, p[0]), p[0]))


def fast_control(quad, ctx, distance=cas._edit):
    return nearest(cas.render(quad.c_tree), ctx["authored_pairs"], distance)[1]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def controls():
    # Small exhaustive check includes equal renderings with distinct payloads,
    # input order, nearest by distance rather than length, and absence of a key.
    strings = ("", "x", "y", "xy", "yx", "xx", "α")
    count = 0
    for query, a, b, c in product(strings, repeat=4):
        pairs = [(a, 0), (b, 1), (c, 2)]
        expected = min(pairs, key=lambda p: (cas._edit(query, p[0]), p[0]))
        require(nearest(query, pairs) is expected, "choice differs from original min")
        count += 1
    # First length-nearest key costs one. Shorter lexicographic rival also
    # costs one and must win. Pruning on >= instead of > fails this case.
    require(nearest("ab", [("ac", 0), ("a", 1)])[1] == 1, "equal bound pruned")
    require(nearest("ab", [("ab", 0), ("ab", 1)])[1] == 0, "duplicate key")
    require(nearest("ab", [("ab", 1)])[1] == 1, "context contamination")
    return count


class SmallCorpora:
    """Supply the existing builder with the 26 smaller corpus files only."""

    @staticmethod
    def glob(pattern):
        return (p for p in cas.DATA_DIR.glob(pattern) if p.parent.name != "lean_workbook")


def fixture():
    raw = cas.build_quadruples(SmallCorpora())
    quads = cas.dedup_by_target(raw)
    require((len(raw), len(quads)) == (914, 398), "unexpected subset admission count")
    # Build the original nearest-authored pool from ALL plain-canonical trees.
    # No typed-skeleton pass over the workbook is required for this pool.
    trees = {}
    for path in sorted(cas.DATA_DIR.glob("*/nodes.json")):
        for node in json.loads(path.read_bytes())["statement_nodes"]:
            trees[node["statement_id"]] = cas.parse_template(
                node["structural_signature"]["anonymized_template"])
    corpus = SimpleNamespace(trees=trees)
    ctx, _ = cas.build_context([], corpus)
    report = Path(__file__).parent / "results/corpus_analogy_v07_ceilings.json"
    saved = json.loads(report.read_bytes())
    surfaces = cas.leakage_surfaces(quads, cas.build_splits(quads))
    require(json.loads(json.dumps(surfaces)) == saved["leakage_surfaces"], "split drift")
    require(cas.family_inventory(quads, corpus) == saved["family_inventory"], "family drift")
    keys = {k for k, _ in ctx["authored_pairs"]}
    require(len(keys) == len(ctx["authored_pairs"]), "rendering no longer unique")
    require(all(q.target not in keys for q in raw), "target appears in the whole corpus")
    require("corpus" not in ctx, "sighted context")
    return quads, ctx, keys


def cases(quads, keys):
    """Reproduce the test's cyclic target replacement within each split."""
    used = set()
    for axis, split in cas.build_splits(quads).items():
        held = [q for q in quads if split[q.target] == "holdout"]
        selected = set()
        for i, q in enumerate(held):
            rendering = cas.render(q.c_tree)
            exact = rendering in keys
            take = exact not in selected and rendering not in used
            if take:
                selected.add(exact)
                used.add(rendering)
            dirty = replace(q, d_tree=held[(i + 1) % len(held)].d_tree,
                            expansion_leaves=(), renamed_leaves=())
            require(q.target != dirty.target, "poison did not change target")
            yield axis, exact, take, q, dirty


def benchmark():
    start = process_time()
    exhaustive = controls()
    quads, ctx, keys = fixture()
    pairs = ctx["authored_pairs"]
    population = Counter()
    results = []
    edits = 0

    def counted(left, right):
        nonlocal edits
        edits += 1
        return cas._edit(left, right)

    # Held only by the scorer. Neither control receives this table.
    nonexact_answers = {}
    for axis, exact, take, q, dirty in cases(quads, keys):
        population[axis, exact] += 1
        if not take:
            continue
        if process_time() - start > 185:
            raise TimeoutError("sample exceeded CPU allowance")
        edits = 0

        # Run both controls twice, without sharing the clean answer with the
        # poisoned query. No distance or result survives a nearest() call.
        queries = (q, dirty)
        then = perf_counter()
        original = [cas.ctl_nearest_authored(row, ctx) for row in queries]
        baseline_s = perf_counter() - then
        then = perf_counter()
        fast = [fast_control(row, ctx, counted) for row in queries]
        candidate_s = perf_counter() - then
        require(fast == original and fast[0] == fast[1], "disagreement or leaked target")
        if not exact:
            nonexact_answers[cas.render(q.c_tree)] = original[0]
        leak = [cas.ctl_symbolic_oracle(row, ctx) for row in queries]
        require(leak[0] != leak[1], "poison missed deliberately sighted control")
        results.append(dict(axis=axis, c=q.c_id, exact=exact,
                            original_s=round(baseline_s, 6), candidate_s=round(candidate_s, 6),
                            original_edits=2 * len(pairs), candidate_edits=edits,
                            answer_sha256=sha256(cas.render(fast[0]).encode()).hexdigest()))

    require(len(results) == 7 and len({r["axis"] for r in results}) == 4,
            "sample composition changed")
    # Separate second measurement. Score after both independent calls.
    edits = calls = 0
    seconds = 0.0
    for _, exact, _, q, dirty in cases(quads, keys):
        if process_time() - start > 210:
            raise TimeoutError("verification exceeded CPU allowance")
        then = perf_counter()
        clean_guess = fast_control(q, ctx, counted)
        poison_guess = fast_control(dirty, ctx, counted)
        seconds += perf_counter() - then
        calls += 2
        query = cas.render(q.c_tree)
        require(clean_guess == poison_guess, "candidate leaked target")
        require(cas.ctl_symbolic_oracle(q, ctx) != cas.ctl_symbolic_oracle(dirty, ctx),
                "oracle survived poison")
        if exact:
            require(cas.render(clean_guess) == query, "missed exact rendering")
        else:
            require(clean_guess == nonexact_answers[query], "unmatched nonexact query")
    return dict(exhaustive=exhaustive, candidates=len(pairs), distinct_renderings=len(keys),
                all_fast=dict(calls=calls, edits=edits, seconds=round(seconds, 6)),
                holdouts={axis: dict(exact=population[axis, True], other=population[axis, False])
                          for axis in cas.SPLIT_NAMES},
                rows=results, cpu_s=round(process_time() - start, 3))


if __name__ == "__main__":
    print(json.dumps(benchmark(), indent=2))
