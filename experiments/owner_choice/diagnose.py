"""Post-opening diagnostics only. Gold-role substitutions are not language results."""

from collections import Counter
from functools import lru_cache
import json

from . import audit, learn, report, trial
from .episodes import cases
from .language import read


def examples(schedule):
    """Deduplicate exact sentences before counting intent or pointer errors."""
    index = {}

    def add(line, kind, owner=None, box=None, item=None, value=None):
        target = (kind, *[v.lower() if v else None for v in (owner, box, item)], value)
        if index.setdefault(line, target) != target:
            raise ValueError("Conflicting targets")

    for c in schedule:
        if c.revision or c.variant not in ("regular", "explicit0", "explicit1"):
            continue
        for f, sentence in zip(c.facts, c.lines[:-1], strict=True):
            add(sentence, "other" if f.capacity is None else "capacity",
                f.owner, f.container, f.item, f.count)
        add(c.lines[-1], "decline")
        add(c.question, "ask", c.explicit_owner, c.container, c.items[c.q])
        for owner, reply in zip(c.owners, c.replies):
            add(reply, "reply", owner)
        add(c.invalid, "reply")
    return index


def examine(model, population):
    schedule = cases(population)
    trusted = audit.expected(population)
    labels = examples(schedule)

    @lru_cache(None)
    def predict(text):
        return learn.predict(model, text)

    counts = {}
    for line, y in labels.items():
        x = predict(line)
        kind = y[0]
        if kind in ("ask", "reply") and y[1]:
            kind = "named_" + kind
        row = counts.setdefault(kind, Counter())
        row.update(total=1, intent=x[0] == y[0], exact=x == y, addresses=x[1:] == y[1:])
        for field, a, b in zip(learn.ROLES, x[1:], y[1:]):
            if b is not None:
                row[field] += a == b

    def replace(text, mode):
        x = predict(text)
        if text not in labels:
            return x
        y = labels[text]
        if mode == "intent":
            # Only separate the two attributes after locating a complete statement.
            return (y[0], *x[1:]) if x[0] in learn.INTENTS[:2] and y[0] in learn.INTENTS[:2] else x
        if mode == "addresses":
            return (x[0], *y[1:]) if x[0] in learn.INTENTS[:2] and y[0] in learn.INTENTS[:2] else x
        if y[0] in mode:
            return y
        return x

    substitutions = {}
    for label, mode in [("original", ()), ("attribute", "intent"), ("slots", "addresses"),
                        ("statements", ("capacity", "other", "decline")), ("questions", ("ask",)),
                        ("replies", ("reply",)), ("all", learn.INTENTS)]:
        def infer(lines, current, pending):
            return read(lambda t: replace(t, mode), lines, current, pending)
        rows, _ = trial.score(schedule, trusted, infer, False)
        subset = [r for r in rows if r["idx"][1] == 0 and r["role"] != "probe"]
        results = report.details(subset, True)
        substitutions[label] = [results["correct"], results["pairs"]]
    if substitutions["all"] != [420, 45]:
        raise ValueError("Gold labels cannot reproduce original proof")
    return dict(sentences=counts, original_proofs_and_pairs=substitutions)


if __name__ == "__main__":
    import torch
    torch.set_num_threads(1)
    result = {}
    for name in trial.READERS:
        trial.check(name)
        arm, seed = name.split("-")
        model = learn.load(arm, int(seed))
        result[name] = {pop: examine(model, pop) for pop in audit.PINS}
    print(json.dumps(result, sort_keys=True, indent=2))
