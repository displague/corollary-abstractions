"""ADR 0078. Balance the direction of information flow within each training example."""
import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from random import Random
from time import perf_counter

import numpy as np
import torch
from torch.nn import functional as F

from amount_attention import view
from owned import request
import participant_reader as readers
from qualifier_examples import PEOPLE, UNITS, group


def reports(rng, passive, before):
    source = rng.choice(("said", "reported", "announced", "described", "mentioned",
                         "explained", "delivered", "sent", "written" if passive else "wrote"))
    listener = rng.choice(("heard", "received", "noticed", "observed", "understood",
                           "read", "seen" if passive else "saw"))
    join = rng.choice(("and", "and then", "but also"))
    if passive:
        subject = rng.choice(("The following" if before else "This", "The statement",
                              "The message", "This information", "The report"))
        form = rng.choice(("was", "has been", "was just"))
        again = rng.choice(("", "was ")) if form != "has been" else ""
        frame = f"{subject} {form} {{x}} by {{a}} {join} {again}{{y}} by {{b}}."
    else:
        ref = rng.choice(("the following" if before else "this", "the statement",
                          "the message", "it", "the report", "this information"))
        frame = f"{{a}} {{x}} {ref} {join} {{b}} {{y}} it."
    return frame, source, listener


def rows(n=3200):
    rng = Random(78001)
    for i in range(n):
        before = bool(i % 2)
        sample = list(group(rng, not before))
        turn, _, positions = sample[0]
        fact, offset = view(turn, "local")
        a, b = rng.sample([p for p in PEOPLE if p.casefold() not in fact.tokens], 2)

        def context(line, people=()):
            clause = request(line)
            if not clause or clause.quantities:
                raise ValueError("Invalid context")
            left, right = (clause, fact) if before else (fact, clause)
            delta = (len(clause.tokens) if before else 0) - offset
            roles = tuple(p+delta for p in positions[:4])
            full = replace(fact, tokens=left.tokens+right.tokens, capitals=left.capitals+right.capitals,
                           quantities=((roles[2], turn.quantities[0][1]),))
            if len(full.tokens) > readers.LIMIT or any(full.tokens.count(w.casefold()) != 1 for w in people):
                raise ValueError("Ambiguous example")
            if people:
                return full, roles + tuple(full.tokens.index(w.casefold()) for w in people)
            return full, (-1,)*6

        for passive in (True, False):
            frame, source, listener = reports(rng, passive, before)
            yield context(frame.format(a=a, b=b, x=source, y=listener), (a, b))
            yield context(frame.format(a=a, b=b, x=listener, y=source), (b, a))
        yield context(rng.choice((f"I checked this for {a} and {b}.",
                                  f"I confirmed it with {a} and {b}.",
                                  f"I told both {a} and {b} myself.")))
        yield context(rng.choice((f"The statement was written by {a} and {b}.",
                                  f"Both {a} and {b} heard this.",
                                  f"{a} reported it and {b} did too.",
                                  f"{a} and {b} were there.")))
        for t, _, _ in rng.sample(sample, 2):
            yield t, (-1,)*6


def examples(n=3200):
    data = list(rows(n))
    counts = Counter(w for turn, _ in data for w in turn.tokens)
    anonymous = {p.casefold() for p in PEOPLE} | set(UNITS)
    words = sorted(w for w, c in counts.items() if c >= max(8, n//20)
                   and w not in anonymous and not w.isdecimal())
    return data, dict(zip(words, range(3, 3+len(words))))


def arrays(data, vocab, domains):
    x = np.asarray([readers.encode(t, vocab, domains) for t, _ in data], dtype="<i2")
    y = np.asarray([r for _, r in data], dtype="<i2")
    hashed = sha256(json.dumps(vocab, sort_keys=True).encode())
    hashed.update(x.tobytes())
    hashed.update(y.tobytes())
    seen = {}
    conflicts = set()
    for row, target in zip(x, y, strict=True):
        code, value = row.tobytes(), target.tobytes()
        if seen.setdefault(code, value) != value:
            conflicts.add(code)
    audit = dict(rows=len(x), unique=len(seen), conflicts=len(conflicts),
                 positives=int((y[:, 0] >= 0).sum()), digest=hashed.hexdigest())
    return x, y, audit


def fit(x, y, vocab, domains, seed, device, *, build=readers.Reader):
    torch.manual_seed(seed)
    model = build(vocab, domains).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
    for _ in range(8):
        for ids in torch.randperm(len(x), device=device).split(192):
            gate, scores = model(x[ids])
            target = y[ids]
            intent = F.binary_cross_entropy_with_logits(gate, target[:, 0].ge(0).float())
            roles = F.cross_entropy(scores, target, ignore_index=-1, reduction="sum")
            loss = intent + roles / target.ge(0).sum().clamp_min(1)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
    return model.cpu().eval()


def train(device):
    start = perf_counter()
    data, vocab = examples()
    for arm in readers.ARMS:
        domains = readers.lexicon.load() if arm == "external" else {}
        x, y, audit = arrays(data, vocab, domains)
        print(arm, audit, len(vocab), flush=True)
        if audit["conflicts"]:
            raise ValueError("Conflicting training targets")
        inputs, targets = [torch.tensor(a, dtype=torch.long, device=device) for a in (x, y)]
        for seed in readers.SEEDS:
            path = readers.path(readers.ROOT, arm, seed)
            if path.exists():
                raise FileExistsError(path)
            model = fit(inputs, targets, vocab, domains, seed, device)
            path.parent.mkdir(parents=True, exist_ok=True)
            meta = readers.metadata(arm, seed, audit["digest"])
            with path.open("xb") as f:
                torch.save(dict(meta=meta, vocab=vocab, state=model.state_dict()), f)
            loaded = readers.load(readers.ROOT, arm, seed, domains, audit["digest"])
            if (loaded.vocab != vocab or any(not torch.equal(p, loaded.state_dict()[k])
                                            for k, p in model.state_dict().items())):
                raise ValueError("Changed weights after saving")
            print(arm, seed, sum(p.numel() for p in model.parameters()), path.stat().st_size,
                  round(perf_counter()-start, 2), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    train(parser.parse_args().device)
