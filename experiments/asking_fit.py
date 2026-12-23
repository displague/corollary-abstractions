"""Train only whether the current user message requests a number."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys
from time import perf_counter

import torch

if __name__ == "__main__":
    sys.path.append(str(Path(__file__).resolve().parents[1]))
import asking_lessons
import inquiry_fit as fit
import turn_sources
from inquiry_fit import digest, reader, SEEDS


ARMS = ("ordered", "bag", "generated")


def words(text):
    return tuple("0" if w.isdigit() or reader.number(w) is not None else w
                 for w in reader.tokens(text) if w.isalpha() or w.isdigit())


def encode(seq, vocab, arm):
    if arm not in ARMS or not 1 <= len(seq) <= reader.WIDTH:
        raise ValueError("Unsupported message or treatment")
    values = tuple(w if w == "0" or w in vocab else "<other>" for w in seq)
    return tuple(sorted(values)) if arm == "bag" else values


def materials():
    pairs = list(asking_lessons.lessons())
    synthetic = [(words(s), y) for _, yes, no in pairs for s, y in ((yes, 1), (no, 0))]
    if len(pairs) != 1440 or not all(1 <= len(x) <= reader.WIDTH for x, y in synthetic):
        raise ValueError("Unexpected lessons")
    records, screen = turn_sources.dataset(arities=(2, 3, 4))
    authentic = []
    for body, question, _ in records:
        a, b = words(body), words(question)
        if a and b and len(a+b) <= reader.WIDTH:
            authentic.extend(((a+b, 1), (a, 0), (b, 1), (a, 0)))
    counts = Counter(w for x, _ in synthetic+authentic for w in x if w != "0")
    common = sorted(w for w, _ in counts.most_common(500) if counts[w] >= 5)
    vocab = {w: i for i, w in enumerate(common, 3)}
    rng = Random(8179)
    replacements = []
    for _ in range(len(authentic)//2):
        index = rng.randrange(len(pairs))*2
        replacements.extend(synthetic[index:index+2])
    return vocab, synthetic, authentic, replacements, dict(
        source=screen["train_sha256"], screened=len(records), usable=len(authentic)//4,
        synthetic=digest(pairs), genuine=digest(authentic), pairs=len(pairs))


def dataset(records, vocab, arm):
    rows = [(encode(x, vocab, arm), y, [0]*len(x)) for x, y in records]
    counts = Counter((x, y) for x, y, _ in rows)
    conflicts = sum(min(n, counts[(x, 1)]) for (x, y), n in counts.items() if not y)
    return rows, dict(rows=len(rows), inputs=digest(rows), forced=conflicts,
                      labels=digest([y for _, y, _ in rows]))


def train(directory):
    directory.mkdir(parents=True, exist_ok=False)
    start = perf_counter()
    vocab, pairs, real, replacements, screen = materials()
    receipt = dict(torch=str(torch.__version__), training=screen, vocabulary=digest(vocab),
                   words=len(vocab), epochs=8, conditions={}, weights={})
    for arm in ARMS:
        records = pairs+(replacements if arm == "generated" else real)
        rows, audit = dataset(records, vocab, arm)
        receipt["conditions"][arm] = audit
        if audit["labels"] != receipt["conditions"]["ordered"]["labels"]:
            raise ValueError("Changed label ordering")
        for seed in SEEDS:
            begin = perf_counter()
            model, initial = fit.train_model(rows, vocab, seed)
            if arm != "ordered" and receipt["weights"][f"ordered-{seed}"]["initial"] != initial:
                raise ValueError("Changed initial parameters")
            path = directory/f"{arm}-{seed}.pt"
            with path.open("xb") as stream:
                torch.save(dict(format=reader.FORMAT, vocab=model.vocab, blind=False,
                                seed=seed, weights=model.state_dict()), stream)
            raw = path.read_bytes()
            receipt["weights"][path.stem] = dict(
                initial=initial, bytes=len(raw), sha256=sha256(raw).hexdigest(),
                parameters=sum(p.numel() for p in model.parameters()), seconds=round(perf_counter()-begin, 4))
            print(path.stem, file=sys.stderr, flush=True)
    return dict(**receipt, seconds=round(perf_counter()-start, 3))


if __name__ == "__main__":
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    with fit.plain.offline():
        print(json.dumps(train(Path(sys.argv[1])), indent=2, sort_keys=True))
