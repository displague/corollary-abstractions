"""Audit training opportunities without exposing any source material."""
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path

if __package__:
    from . import turn_sources as source
    from .operation_program import Op, Program, Python
else:
    import turn_sources as source
    from operation_program import Op, Program, Python


def alternatives(key, values):
    """Other unordered pairs at the original operation, counting each pair once."""
    selected = Program.decode(key)
    answer = selected.execute(values, Python)
    if answer is None or answer < 0:
        raise ValueError("Unusable source key")
    for i, j in combinations(range(len(values)), 2):
        if {i, j} == set(key[1:]):
            continue
        orientations = [(i, j)]
        if selected.op in (Op.SUBTRACT, Op.DIVIDE):
            orientations.append((j, i))
        for a, b in orientations:
            total = Program(selected.op, a, b).execute(values, Python)
            if total is not None and total >= 0 and total != answer:
                yield i, j
                break


def report(rows):
    by_body = defaultdict(Counter)
    counts, distinct, opportunities = Counter(), Counter(), Counter()
    for body, _, key in rows:
        text = source.parse(body)
        if not text or len(text.values) not in (3, 4):
            raise ValueError("Expected three or four quantities")
        n = len(text.values)
        counts[n] += 1
        distinct[n] += len(set(text.values)) == n
        by_body[text.words][tuple(sorted(key[1:]))] += 1
        opportunities[len(list(alternatives(key, text.values)))] += 1
    return dict(arities=counts, distinct_values=distinct, legal_alternatives=opportunities,
                masked_bodies=len(by_body), changed_pairs=sum(len(c) > 1 for c in by_body.values()),
                hidden_min_errors=sum(c.total()-max(c.values()) for c in by_body.values()))


def run():
    previous = Path(__file__).with_name("results")/"turn_fit.json"
    # The fit receipt appends two fields after this source screen.
    screen = json.loads(previous.read_bytes())["training"]["source"]
    del screen["tokenized"], screen["tokenized_operations"]
    if source.dataset()[1] != screen:
        raise ValueError("Earlier training source changed")
    rows, audit = source.dataset(arities=(3, 4))
    return dict(screen=audit, opportunities=report(rows))


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
