"""Opened diagnostics on the actual mixed training vocabulary and two styles."""
from collections import Counter
import json
from pathlib import Path
import sys

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import legal_reader as legal
import legal_score as grade
from legal_reader import reader as q
from quantity_examples import labeled
import train_quantity_reader as train


SEED = 61102


def encoded(text, vocab):
    return tuple(vocab.get(w, 1) for w in text.words)


def material(vocab):
    rows = train.generate(True)
    known = {encoded(row.text, vocab) for row in rows}
    observed = set(known)
    train_counts = Counter()
    openings = Counter()
    for row in rows:
        if len(row.text.values) == 3 and row.labels[0] == 0 and row.labels[3] > 0:
            train_counts[row.labels[3]] += 1
            if row.prior is None:
                openings[row.labels[3]] += 1
    fresh = []
    for raw, plan, target in labeled(seed=SEED, count=4500):
        if plan[0] != "new" or plan[3] < 0:
            continue
        text = q.parse(raw)
        ids = encoded(text, vocab)
        if len(text.values) == 3 and ids not in observed:
            fresh.append((text, plan, target))
            observed.add(ids)
    lines = grade.reference.schedule(grade.HERE)
    keys = grade.labels(lines)
    writer = []
    for line, key in zip(lines, keys, strict=True):
        if key["kind"] == "rate":
            text = q.parse(line)
            d = key["divisor"]-1
            i, j = [s for s in range(3) if s != d]
            writer.append((text, ("new", i, j, d), None))
    if any(encoded(t, vocab) in known for t, _, _ in writer):
        raise ValueError("Unexpected training overlap")
    return rows, dict(generated=fresh, writer=writer), dict(
        draws=len(rows), known=len(known), train_counts=train_counts, openings=openings)


def masked(text, vocab, arm):
    if arm == "full":
        return vocab
    if arm == "structure":
        return {q.NUM: vocab[q.NUM]}
    if arm != "adjacent":
        raise ValueError("Unexpected arm")
    words = {text.unit(i) for i in range(len(text.values))}
    return {w: vocab[w] for w in text.words if w in vocab and w not in words}


def analyze(rows, models, arm, known):
    batches = []
    for text, _, _ in rows:
        changed = masked(text, models[0].vocab, arm)
        features = q.features(text, None, changed)
        if features[1:] != q.features(text, None, models[0].vocab)[1:]:
            raise ValueError("Structural change under vocabulary masking")
        batches.append(features)
    by_position = {i: Counter() for i in range(1, 4)}
    unseen = Counter()
    seen = set(known)
    records = []
    for start in range(0, len(rows), 32):
        x = tuple(torch.tensor(col) for col in zip(*batches[start:start+32]))
        scores = [m(*x) for m in models]
        for j, (text, plan, target) in enumerate(rows[start:start+32]):
            counts = by_position[plan[3]+1]
            counts["rows"] += 1
            ids = encoded(text, masked(text, models[0].vocab, arm))
            first = ids not in seen
            seen.add(ids)
            unseen["rows"] += first
            per_seed = [tuple(t[j] for t in outputs) for outputs in scores]
            original = q.agree([q.Reader.decide(s, text, None) for s in per_seed])
            preserved = q.agree([legal.decide(s, text, True) for s in per_seed])
            for name, vote in (("original", original), ("preserve", preserved)):
                counts[name+"_right"] += vote[0] == plan
                counts[name+"_pass"] += vote[0] == q.PASS
                counts[name+"_wrong"] += vote[0] != q.PASS and vote[0] != plan
                if first:
                    unseen[name+"_right"] += vote[0] == plan
                    unseen[name+"_pass"] += vote[0] == q.PASS
                    unseen[name+"_wrong"] += vote[0] != q.PASS and vote[0] != plan
                if target is not None:
                    counts[name+"_exact"] += vote == (plan, target)
            records.append([original, preserved])
    total = Counter()
    for tally in by_position.values():
        total.update(tally)
    keys = [tuple(w for w in x[0] if w) for x in batches]
    return dict(by_position=by_position, total=total, distinct=len(set(keys)), unseen=unseen,
                echoes=sum(key in known for key in keys), digest=grade.chat.fit.digest(records))


def run():
    models = [q.load(q.DIRECTORY/f"mixed-{seed}.pt") for seed in q.SEEDS]
    legal.native.parameters(models)
    vocab = models[0].vocab
    train_rows, data, inventory = material(vocab)
    results = {name: {} for name in data}
    for name, rows in data.items():
        inventory[name] = grade.chat.fit.digest([(t.words, t.values, p, y) for t, p, y in rows])
    for arm in ("full", "adjacent", "structure"):
        known = {encoded(r.text, masked(r.text, vocab, arm)) for r in train_rows}
        for name, rows in data.items():
            results[name][arm] = analyze(rows, models, arm, known)
    return dict(seed=SEED, models=legal.native.PIN, inventory=inventory, results=results)


if __name__ == "__main__":
    torch.set_num_threads(1)
    with torch.inference_mode(), grade.chat.ref.replay.trial.plain.offline():
        print(json.dumps(run(), indent=2, sort_keys=True))
