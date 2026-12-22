"""ADR 0086. A nearest-example diagnostic with a supplied subtraction task."""
from collections import Counter
from dataclasses import replace
from itertools import combinations, permutations
import json
from math import sqrt

from operation_identity import anonymous
from operation_program import Program, Python
from quantity_literals import parse, NUM

MODES = ("position", "local", "repeat", "links", "no_tail", "reversed_demo")


def features(text, choice, mode):
    """Neither names, verbs, reference answers nor pair IDs have special status."""
    _, i, j = choice
    words = text.words
    counts = Counter(words)
    ids = anonymous(text)
    sites = {}
    result = {("before", i < j)}
    for side, p in enumerate((text.positions[i], text.positions[j])):
        for d in (*range(-4, 0), *range(1, 5)):
            if 0 <= p+d < len(words):
                w = words[p+d]
                site = (side, d)
                result.add(("site", site, w == NUM))
                if mode != "position":
                    result.add(("word", site, w))
                if mode == "repeat" and w != NUM and counts[w] > 1:
                    result.add(("repeated", site))
                sites[site] = p+d
    if mode in ("links", "no_tail", "reversed_demo"):
        if mode != "no_tail":
            for d in range(-min(8, len(words)), 0):
                sites[2, d] = len(words)+d
        for (a, x), (b, y) in combinations(sites.items(), 2):
            if a[0] != b[0] and x != y and words[x] != NUM and ids[x] == ids[y]:
                result.add(("equal", a, b))
    return result


def nearest(text, examples, mode):
    """Compare program proposals directly with the demonstrated correct bindings."""
    ranks = []
    for i, j in permutations(range(len(text.values)), 2):
        candidate = features(text, (1, i, j), mode)
        for source, reference in enumerate(examples):
            similarity = len(candidate & reference)/sqrt(len(candidate)*len(reference))
            ranks.append((-similarity, (1, i, j), source))
    best, choice, source = min(ranks)
    tied = {p for score, p, _ in ranks if score == best}
    return choice, source, len(tied)


def prepare(rows):
    texts, swaps, names = [], [], set()
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        left, right = parse(a[1]), parse(b[1])
        diffs = [(u, v) for u, v in zip(left.words, right.words, strict=True) if u != v]
        if (len(diffs) != 1 or NUM in diffs[0] or left.values != right.values
                or a[0] != b[0] or a[2] != (1, b[2][2], b[2][1]) or a[3] != -b[3] or not a[3]):
            raise ValueError("Expected a question pair with opposite transfers")
        x, y = diffs[0]
        swap = {x: y, y: x}
        names.update(swap)
        for t, (_, _, program, answer) in zip((left, right), (a, b), strict=True):
            if (Program.decode(program).execute(t.values, Python) != answer or
                    min(t.words.count(x), t.words.count(y)) < 1):
                raise ValueError("Missing referent or invalid answer")
            texts.append(t)
            swaps.append(replace(t, words=tuple(swap.get(w, w) for w in t.words)))
    return texts, swaps, names


def measures(rows, choices, swaps):
    correct = []
    for (_, question, gold, value), choice in zip(rows, choices, strict=True):
        answer = Program.decode(choice).execute(parse(question).values, Python)
        correct.append(choice == gold and answer == value)
    pairs = [label for (label, *_), ok, other in zip(rows[::2], correct[::2], correct[1::2],
                                                     strict=True) if ok and other]
    return dict(exact=sum(correct), complete=pairs, both=len(pairs), choices=choices,
                changed=sum(a != b for a, b in zip(choices, swaps, strict=True)))


def orientation_counts(support, queries):
    """Enumerate consistent reversals without changing either question or features."""
    demos, _, _ = prepare(support)
    texts, _, _ = prepare(queries)
    variants = [(features(t, (op, i, j), "links"), features(t, (op, j, i), "links"))
                for t, (_, _, (op, i, j), _) in zip(demos, support, strict=True)]
    counts = []
    for mask in range(1 << (len(support)//2)):
        examples = [row[(mask >> (k//2)) & 1] for k, row in enumerate(variants)]
        choices = [nearest(t, examples, "links")[0] for t in texts]
        counts.append(measures(queries, choices, choices)["both"])
    return counts


def run(support, queries, readers):
    import torch
    from operation_reader import encode, SLOTS
    demos, _, trained_names = prepare(support)
    texts, swapped, test_names = prepare(queries)
    if (trained_names & test_names or len(set(t.words for t in demos+texts)) != len(demos+texts)
            or len(set(q[0] for q in queries))*2 != len(queries)):
        raise ValueError("Check example separation")
    inputs = texts + swapped
    n = len(texts)
    answers = {"fixed": measures(queries, [(1, 0, 1)]*n, [(1, 0, 1)]*n)}
    for mode in MODES:
        examples = []
        for text, (_, _, (op, i, j), _) in zip(demos, support, strict=True):
            choice = (op, j, i) if mode == "reversed_demo" else (op, i, j)
            examples.append(features(text, choice, mode))
        calls = [nearest(t, examples, mode) for t in inputs]
        choices, sources, ties = zip(*calls, strict=True)
        result = measures(queries, choices[:n], choices[n:])
        answers[mode] = dict(result, sources=sources[:n], tied_choices=ties[:n])
    with torch.inference_mode():
        for seed, model in readers.items():
            full = model.predict_many(inputs)
            scores = model(*encode(inputs, model.vocab, False))
            indices = scores[:, 1].flatten(1).argmax(1).tolist()
            restricted = [(1, *divmod(k, SLOTS)) for k in indices]
            answers[f"words-{seed}"] = measures(queries, full[:n], full[n:])
            answers[f"restricted-{seed}"] = measures(queries, restricted[:n], restricted[n:])
    return dict(examples=len(support), questions=n, pairs=n//2, names=len(test_names),
                orientation_counts=orientation_counts(support, queries),
                known_names=sorted(test_names & set(next(iter(readers.values())).vocab)),
                results=answers)


if __name__ == "__main__":
    import operation_trial as trial
    from operation_exchange_probes import PROBES
    from operation_exchange_support import SUPPORT

    trial.torch.set_num_threads(1)
    models, _ = trial.models(trial.WEIGHTS, json.loads(trial.RECORD.read_bytes())["weights"])
    results = run(SUPPORT, PROBES, {seed: models[f"words-{seed}"] for seed in trial.SEEDS})
    print(json.dumps(results, sort_keys=True))
