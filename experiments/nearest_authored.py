"""Exact nearest rendering for the analogy novelty control. See docs/ANALOGY-COST.md."""


def nearest(query, pairs, distance):
    """Minimize (unit-cost character edit distance, rendering) over a sequence.

    The pool must support repeated iteration in the same order. Keep the first
    entry on a complete tie, even when two payloads have the same rendering.
    """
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
