"""Train four matched readers. The only external data are fixed replay embeddings."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

from concepts import LIMIT
from label_reader import ARMS, DIRECTORY, LABELS, LEXICAL, SEEDS, Reader, encode, replay
from owned import request
from train_quantity_target import EPOCHS, data as previous

QUARTETS = 7200
BATCH = 192
OWNERS = ("Riva", "Nola", "Lian", "Sefa", "Tavi", "Hanne")
FAMILIAR = ("amber green yellow grey silver copper red gold blue black white pink orange lime violet "
            "winter summer spring fall river hill mountain valley star sun moon cloud wind rain snow "
            "open closed early late first final front back left right day night hot cold fast slow "
            "plain dark bright light good clear clean round square old new large small loud soft").split()


def invented(rng):
    return "".join(rng.choice("bcdfgjklmnpqrstvwxz")+rng.choice("aeiou") for _ in range(3))


def contrast(rng, *, annotated=False):
    """Exchange nouns or labels, preserving the bag of words, people and measurement."""
    pick = rng.choice
    a, b = (rng.sample(FAMILIAR, 2) if rng.randrange(2) else (invented(rng), invented(rng)))
    if a == b:
        return None
    owner = pick(OWNERS)
    obj = invented(rng)
    subject = pick((f"{owner}'s {obj}", f"the {obj} owned by {owner}",
                    f"the {obj} that belongs to {owner}", f"the {obj} of {owner}"))
    unit = pick(("pebs", "stones", "pens", "beans", "cards", "balls", "crates"))
    amount = f"{rng.randint(3, 40)} {unit}"
    roles = pick((("capacity", "count"), ("capacity", "current count"), ("limit", "count"),
                  ("maximum capacity", "current count"), ("maximum", "current contents")))
    label = pick(("label", "code", "mark", "heading", "sign", "symbol", "tag", "field", "line"))
    assigns = pick((
        "the {x} is marked {p} and the {y} is marked {q}",
        "{p} means the {x} and {q} means the {y}",
        "we use {p} for the {x} and {q} for the {y}",
        "the {x} has the {p} {k} while the {y} has the {q} {k}",
        "{p} indicates {x}, {q} indicates {y}",
        "the {x} is {p} but the {y} is {q}",
        "I call the {x} {p} and the {y} {q}",
        "the {p} {k} gives the {x} and the {q} {k} gives the {y}",
        "the {x} goes under {p}, the {y} under {q}",
        "{p} stands for {x}, and {q} stands for {y}",
        "I wrote {p} beside the {x} and {q} beside the {y}",
        "the {k} for {x} reads {p} and the {k} for {y} reads {q}",
        "the {x} uses {p}, whereas the {y} uses {q}",
        "{p} is for the {x} and {q} is for the {y}",
        "the {x} is listed as {p} and the {y} as {q}",
        "I gave the {x} the {k} {p} and the {y} the {k} {q}"))
    value = pick((f"the {a} {label} says {amount}", f"the {label} {a} reads {amount}",
                  f"{a} is {amount}", f"{amount} is the figure for {a}",
                  f"under {a} I have {amount}", f"the {a} value is {amount}",
                  f"we have {amount} on the {a} {label}", f"{amount} goes with {a}",
                  f"the entry for {a} is {amount}", f"it says {amount} next to {a}"))
    intro = pick((f"for {subject}, ", f"on {subject}, ", f"with {subject}, ",
                  f"when looking at {subject}, ", f"in the record for {subject}, "))
    join = pick((". ", ", and ", ". Here ", ". On the sheet ", ". Today ", ". In this case "))
    later = bool(rng.randrange(2))
    rows = []
    for p, q in ((a, b), (b, a)):
        for x, y in (roles, roles[::-1]):
            code = assigns.format(x=x, y=y, p=p, q=q, k=label)
            text = intro+join.join((code, value) if later else (value, code))+"."
            t = request(text)
            if (not t or len(t.quantities) != 1 or t.tokens.count(a) != 2 or t.tokens.count(b) != 1
                    or t.tokens.count(obj) != 1 or t.tokens.count(unit) != 1):
                return None
            rows.append(text if annotated else t.tokens)
    if annotated:
        return rows, (obj, unit, amount.split()[0], owner.casefold())
    if len(set(rows)) != 4 or len({tuple(sorted(tokens)) for tokens in rows}) != 1:
        raise AssertionError("Unmatched contrast")
    return rows


def data(n=QUARTETS):
    groups, vocab = previous()
    if len(vocab) != 197:
        raise ValueError("Target vocabulary changed")
    rows = []
    for group in groups:
        rows.extend(zip(group[:8], (0, 1, 2, 3, 4, 5, 0, 1), strict=True))
    rng = Random(67001)
    count = 0
    for _ in range(3*n):
        quartet = contrast(rng)
        if quartet:
            rows.extend(zip(quartet, (0, 1, 1, 0), strict=True))
            count += 1
            if count == n:
                break
    if count != n:
        raise ValueError("Too few usable quartets")
    return rows, vocab


def codes(rows, vocab, arm, extra):
    """Bind the actual integer input and labels, including deliberate control collisions."""
    x = np.empty((len(rows), LIMIT, 4), dtype="<i2")
    y = np.empty(len(rows), dtype="u1")
    for j, (tokens, label) in enumerate(rows):
        x[j] = encode(tokens, vocab, arm, extra)
        y[j] = label
    h = sha256(x.tobytes())
    h.update(y.tobytes())
    return x, y, h.hexdigest()


def audit(x, y):
    seen, conflicts = {}, set()
    for row, label in zip(x, y, strict=True):
        b = row.tobytes()
        if seen.setdefault(b, label) != label:
            conflicts.add(b)
    return dict(counts=dict(Counter(LABELS[label] for label in y)),
                distinct=len(seen), conflicts=len(conflicts))


def fit(seed, arm, vocab, english, table, x, y, device):
    torch.manual_seed(seed)
    model = Reader(vocab, arm, english, table).to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    rng = torch.Generator(device=device).manual_seed(seed)
    features = torch.as_tensor(x, device=device, dtype=torch.long)
    labels = torch.as_tensor(y, device=device, dtype=torch.long)
    for _ in range(EPOCHS):
        for indices in torch.randperm(len(y), generator=rng, device=device).split(BATCH):
            loss = F.cross_entropy(model(features[indices]), labels[indices])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    model = model.cpu().eval()
    if (not all(torch.isfinite(p).all() for p in model.parameters()) or
            (arm in LEXICAL and not torch.equal(table[1:], model.external[1:]))):
        raise ValueError("Invalid weights or changed external table")
    return model


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, default=DIRECTORY)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    if not args.audit:
        if any((args.output/f"{arm}-{s}.pt").exists() for arm in ARMS for s in SEEDS):
            raise FileExistsError("Refusing to overwrite a label checkpoint")
        args.output.mkdir(parents=True, exist_ok=True)
    start = perf_counter()
    rows, vocab = data()
    print(len(rows), "presentations per pass", len(vocab), "training words", flush=True)
    for arm in ARMS:
        extra, _, _ = replay(DIRECTORY.parent, arm, SEEDS[0])
        x, y, signature = codes(rows, vocab, arm, extra)
        print(arm, audit(x, y), flush=True)
        if args.audit:
            continue
        for seed in SEEDS:
            english, table, dependency = replay(DIRECTORY.parent, arm, seed)
            if english != extra:
                raise ValueError("Replay dictionaries differ")
            net = fit(seed, arm, vocab, english, table, x, y, args.device)
            path = args.output/f"{arm}-{seed}.pt"
            with path.open("xb") as f:
                torch.save(dict(version=1, arm=arm, seed=seed, vocab=vocab, state=net.state_dict(),
                                labels=LABELS, replay=dependency, examples=signature), f)
            print(path.name, sum(p.numel() for p in net.parameters()),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
