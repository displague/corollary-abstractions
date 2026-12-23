"""Fit small operation readouts. Only screened training material enters this module."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import observation_fit as base
import turn_lessons
import turn_sources


ARMS = ("full", "hidden", "broken", "generated", "repeat")
SEEDS = (11, 23, 47)
FORMAT = "turn-program-1"
MISSING = len(base.PROGRAMS)
EPOCHS = 10


def digest(rows):
    return sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()


def inventory(real, synthetic):
    """Keep the shared training vocabulary fixed even when replacing the real lessons."""
    def common(rows, threshold):
        counts = Counter(w.lower() for a, b, _ in rows for w in a+b if not w.isdigit())
        return {w for w, n in counts.items() if n >= threshold}
    words = common(real, 4) | common(synthetic, 15)
    return {w: i for i, w in enumerate(sorted(words), 2)}


def encode(a, b, vocab, forms, arm):
    """Addresses are assigned before the question. Hidden reveals no query features."""
    if arm not in ARMS or not a or not b or len(a+b) > base.WIDTH:
        raise ValueError("Invalid input pair")
    if arm == "hidden":
        b = ("",)
    align = base.links.python if arm not in ("hidden", "broken") else None
    ids, flags = base.features(a+b, len(a), vocab, forms, align)
    local = {}
    for i, w in enumerate(a+b):
        if w.isalpha() and ids[i] == 1:
            side = arm == "broken" and i >= len(a)
            key = (side, w.lower())
            ids[i] = local.setdefault(key, len(vocab)+2+len(local))
    return ids, flags


def repeated(pairs):
    """Keep row-by-row labels but repeat only one query in each of two scenes."""
    for a, b in zip(pairs[::2], pairs[1::2], strict=True):
        if (a[0][-1], a[1][-1]) != (b[0][-1], b[1][-1]):
            raise ValueError("Unequal strata")
        yield from (a[0], b[1], a[0], b[1])


def materials():
    records, audit = turn_sources.dataset()
    real = []
    for source, query, choice in records:
        a, b = base.tokens(source), base.tokens(query)
        if a and b and len(a+b) <= base.WIDTH:
            real.append((a, b, base.PROGRAMS.index(base.Program.decode(choice))))
    audit["tokenized"] = len(real)
    audit["tokenized_operations"] = dict(Counter(x[-1] for x in real))
    pairs = list(turn_lessons.pairs())
    if len({a[0] for a, _ in pairs}) != len(pairs):
        raise ValueError("Repeated source in the contrast curriculum")
    stories = [r for pair in pairs for r in pair]
    negatives = set(Random(599).sample(range(1440), 480))
    common = [(s, q, label if supported else MISSING)
              for i, (s, q, supported, label) in enumerate(base.lessons(size=1440))
              if supported or i//2 in negatives]
    def tokenize(rows):
        return [(base.tokens(a), base.tokens(b), y) for a, b, y in rows]
    synthetic = tokenize(stories+common)
    repeated_rows = tokenize([*repeated(pairs), *common])
    vocab = inventory(real, synthetic)
    pool = defaultdict(list)
    for row in synthetic:
        pool[row[-1]].append(row)
    rng = Random(42081)
    authentic = real*4
    replacements = [rng.choice(pool[y]) for _, _, y in authentic]
    rows = {arm: (repeated_rows if arm == "repeat" else synthetic)
            + (replacements if arm == "generated" else authentic) for arm in ARMS}
    labels = [y for _, _, y in rows["full"]]
    if set(labels) != set(range(MISSING+1)) or any([y for _, _, y in r] != labels for r in rows.values()):
        raise ValueError("Program roster changed")
    info = dict(source=audit, authentic_draws=len(authentic), pairs=len(pairs), other=len(common),
                labels=dict(Counter(labels)), ordered_labels=digest(labels), generated=digest(synthetic))
    return vocab, rows, info


def prepare(data, vocab, forms, arm):
    features = [encode(a, b, vocab, forms, arm) for a, b, _ in data]
    grouped = defaultdict(Counter)
    facts = defaultdict(Counter)
    for inputs, (a, b, label) in zip(features, data, strict=True):
        grouped[digest(inputs)][label] += 1
        facts[digest(encode(a, b, vocab, forms, "hidden"))][label] += 1
    audit = dict(inputs=digest(features), unique=len(grouped),
                 ambiguous_bodies=sum(len(c) > 1 for c in facts.values()),
                 body_minimum_errors=sum(c.total()-max(c.values()) for c in facts.values()),
                 conflicting=sum(len(c) > 1 for c in grouped.values()),
                 minimum_errors=sum(c.total()-max(c.values()) for c in grouped.values()))
    ids, flags = base.batch(features)
    y = torch.tensor([label for _, _, label in data])
    return (ids, flags, y), audit


def table(vocab):
    return dict(vocab, **{f"<local-{i}>": len(vocab)+2+i for i in range(base.WIDTH)})


def fit(tensors, vocab, seed):
    ids, flags, y = tensors
    lengths = ids.ne(0).sum(1)
    present = y != MISSING
    loss = torch.nn.CrossEntropyLoss()
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = base.Reader(table(vocab))
        initial = sha256(b"".join(t.detach().numpy().tobytes() for t in model.parameters())).hexdigest()
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for batch in torch.randperm(len(y)).split(64):
                n = int(lengths[batch].max())
                logits = model(ids[batch, :n], flags[batch, :n])
                yes = present[batch]
                error = loss(logits[:, :2], yes.long())
                if yes.any():
                    error = error+loss(logits[yes, 2:], y[batch][yes])
                optimizer.zero_grad(set_to_none=True)
                error.backward()
                optimizer.step()
        return model.eval(), initial


def train(folder):
    folder.mkdir(exist_ok=False, parents=True)
    start = perf_counter()
    vocab, datasets, audit = materials()
    forms = base.mention_ewt.verb_forms()
    report = dict(torch=str(torch.__version__), epochs=EPOCHS, vocabulary=digest(vocab),
                  words=len(vocab), ewt=base.mention_ewt.PINS["train"], training=audit,
                  conditions={}, weights={})
    for arm in ARMS:
        tensors, info = prepare(datasets[arm], vocab, forms, arm)
        report["conditions"][arm] = info
        for seed in SEEDS:
            begin = perf_counter()
            model, initial = fit(tensors, vocab, seed)
            if arm != "full" and report["weights"][f"full-{seed}"]["initial"] != initial:
                raise ValueError("Initial weights differ")
            key = f"{arm}-{seed}"
            path = folder/(key+".pt")
            with path.open("xb") as stream:
                torch.save(dict(format=FORMAT, vocab=vocab, arm=arm, seed=seed, state=model.state_dict()), stream)
            raw = path.read_bytes()
            report["weights"][key] = dict(initial=initial, sha256=sha256(raw).hexdigest(), bytes=len(raw),
                                          parameters=sum(p.numel() for p in model.parameters()),
                                          seconds=round(perf_counter()-begin, 4))
            print(key, file=sys.stderr, flush=True)
    return dict(**report, seconds=round(perf_counter()-start, 3))


if __name__ == "__main__":
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with base.plain.offline():
        print(json.dumps(train(Path(sys.argv[1])), sort_keys=True, indent=2))
