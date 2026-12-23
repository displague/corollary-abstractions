"""Question-conditioned pair selection. Training only, no benchmark readers."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch
from torch.nn.functional import cross_entropy

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import turn_fit as prior
from turn_fit import base, digest, turn_sources, SEEDS
from quantity_literals import parse, SLOTS


FORMAT = "binding-1"
ARMS = ("full", "repeat", "hidden", "broken", "generated")
EPOCHS = 8
BATCH = 64
MARKERS = ("<first>", "<second>")


def label(key, n):
    plan = base.Program.decode(key)
    pair = tuple(sorted(key[1:]))
    orientation = base.Program(plan.op, pair.index(plan.left), pair.index(plan.right))
    return n, list(combinations(range(n), 2)).index(pair), base.PROGRAMS.index(orientation)


def tokens(row):
    source, question, key = row
    a, b = base.tokens(source), base.tokens(question)
    parsed = parse(source)
    if not a or not b or len(a+b) > base.WIDTH or not parsed:
        return None
    if tuple(int(w) for w in a if w.isdigit()) != parsed.values:
        return None
    if len(parsed.values) not in (3, 4):
        raise ValueError("Expected three or four amounts")
    return a, b, label(key, len(parsed.values))


def materials():
    import binding_lessons

    records, screen = turn_sources.dataset(arities=(3, 4))
    real = [r for row in records if (r := tokens(row)) is not None]
    stories = list(binding_lessons.pairs())
    if len(stories) != 1440 or len({a for (a, _, _), _ in stories}) != len(stories):
        raise ValueError("Repeated story or wrong roster")
    for (a, _, k), (b, _, other) in stories:
        if a != b or k[0] != other[0] or set(k[1:]) == set(other[1:]):
            raise ValueError("Different story or missing contrast")
    data = [tokens(row) for pair in stories for row in pair]
    repeated = [tokens(row) for row in prior.repeated(stories)]
    if None in data or None in repeated:
        raise ValueError("Unusable training row")
    vocab = prior.inventory(real, data)
    for marker in MARKERS:
        vocab[marker] = len(vocab)+2
    by_label = defaultdict(list)
    for r in data:
        by_label[r[2]].append(r)
    rng = Random(27113)
    authentic = real*4
    replacements = [rng.choice(by_label[y]) for _, _, y in authentic]
    datasets = {arm: (repeated if arm == "repeat" else data)
                + (replacements if arm == "generated" else authentic) for arm in ARMS}
    labels = [y for _, _, y in datasets["full"]]
    if not real or any([y for _, _, y in group] != labels for group in datasets.values()):
        raise ValueError("Misaligned examples or missing authentic rows")
    return vocab, datasets, dict(screen=screen, usable=len(real), usable_sha256=digest(real),
                                 real_draws=len(authentic), synthetic=digest(data), rows=len(labels),
                                 labels=digest(labels), frequencies=dict(Counter(map(str, labels))))


def proposals(a, b, vocab, forms, arm):
    """One masked context per unordered pair. All token links remain identical."""
    if arm not in ARMS:
        raise ValueError("Unknown ablation")
    positions = [i for i, s in enumerate(a) if s.isdigit()]
    if not 2 <= len(positions) <= SLOTS:
        raise ValueError("Unsupported source")
    ids, flags = prior.encode(a, b, vocab, forms, arm)
    left, right = (vocab[m] for m in MARKERS)
    rows = []
    for i, j in combinations(positions, 2):
        marked = ids.copy()
        marked[i], marked[j] = left, right
        rows.append((marked, flags))
    return rows


def prepare(rows, vocab, forms, arm):
    # Flatten proposals once. Each offset identifies one list of competitors.
    offsets, samples, fingerprints = [], [], []
    conflicts, bodies = defaultdict(Counter), defaultdict(Counter)
    for a, b, (n, target, _) in rows:
        items = proposals(a, b, vocab, forms, arm)
        if len(items) != n*(n-1)//2:
            raise ValueError("Lost candidate address")
        offsets.append(len(samples))
        samples.extend(items)
        # One marked row and the shared digit flags determine every other row.
        code = digest(items[0])
        fingerprints.append(code)
        conflicts[code][target] += 1
        hidden = proposals(a, b, vocab, forms, "hidden")
        bodies[digest(hidden[0])][target] += 1
    def forced(groups):
        return sum(c.total()-max(c.values()) for c in groups.values())
    report = dict(inputs=digest(fingerprints), distinct=len(conflicts), minimum_errors=forced(conflicts),
                  body_errors=forced(bodies), proposals=len(samples))
    ids, flags = base.batch(samples)
    y = torch.tensor([r[2] for r in rows])
    return (ids, flags, y, torch.tensor(offsets)), report


def fit(tensors, vocab, seed):
    ids, flags, y, offsets = tensors
    lengths = ids.ne(0).sum(1)
    counts = y[:, 0]*(y[:, 0]-1)//2
    columns = torch.arange(int(counts.max()))
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = base.Reader(prior.table(vocab))
        initial = sha256(b"".join(t.detach().numpy().tobytes() for t in model.parameters())).hexdigest()
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for batch in torch.randperm(len(y)).split(BATCH):
                valid = columns < counts[batch, None]
                index = (offsets[batch, None]+columns)[valid]
                n = int(lengths[index].max())
                out = model(ids[index, :n], flags[index, :n])
                pair = out.new_full(valid.shape, -torch.inf)
                pair[valid] = out[:, 1]-out[:, 0]
                correct = (columns == y[batch, 1, None])[valid]
                loss = (cross_entropy(pair, y[batch, 1])
                        + .35*cross_entropy(out[correct, 2:], y[batch, 2]))
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
        return model.eval(), initial


def train(folder):
    folder.mkdir(exist_ok=False, parents=True)
    start = perf_counter()
    vocab, datasets, audit = materials()
    forms = base.mention_ewt.verb_forms()
    report = dict(torch=str(torch.__version__), epochs=EPOCHS, batch=BATCH, vocabulary=digest(vocab),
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
