"""Fit a small reader on generated sentences only. Never access the evaluation sets."""

import argparse
from collections import Counter
from pathlib import Path
import time

import torch
from torch.nn import functional as F

from concepts import LIMIT
from definition_examples import examples as definitions
from inventory_examples import examples as inventories
from object_reader import DIRECTORY, SEEDS, Reader, encode
from object_roles import ACTIONS, TAGS
from relation_types import NUMERALS

MARKERS = {"ziv", "zivs", "peb", "pebs", "daxs"}


def examples(arm="joint"):
    rows = definitions()
    for t, a, roles in inventories():
        if a != "pass":
            roles = tuple("unit" if w in ("peb", "pebs") else "name" if w == "zivs" else tag
                          for w, tag in zip(t, roles, strict=True))
        rows.append((t, a, roles))
    if arm == "scope":
        from object_scope_examples import examples as negatives
        rows.extend(negatives())
    return rows


def prepare(rows, device, arm="joint"):
    vocabulary = {w for t, _, _ in rows for w in t
                  if not w.isdecimal() and w not in NUMERALS and w not in MARKERS}
    vocab = {w: i for i, w in enumerate(sorted(vocabulary), 3)}
    if arm in ("bound", "scope"):
        vocab.update({"<item>": len(vocab)+3, "<unit>": len(vocab)+4})
    targets = {}
    for tokens, action, roles in rows:
        if len(tokens) != len(roles) or not 0 < len(tokens) <= LIMIT:
            raise ValueError("Training sentence length")
        marks = dict(item="zivs", unit="pebs") if "zivs" in tokens else {}
        key = tuple(map(tuple, encode(tokens, vocab, **marks)))
        tags = [TAGS.index(t) for t in roles] + [-100] * (LIMIT-len(tokens))
        target = ACTIONS.index(action), tags
        if targets.setdefault(key, target) != target:
            raise ValueError(f"Conflicting encoded supervision {tokens}")
    data = [(*key, *value) for key, value in targets.items()]
    return vocab, [torch.tensor(c, device=device) for c in zip(*data, strict=True)]


def fit(seed, vocab, data, epochs=10):
    tokens, ends, actions, tags = data
    device = tokens.device
    torch.manual_seed(seed)
    model = Reader(vocab).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.003)
    weights = torch.ones(len(TAGS), device=device)
    weights[0] = .16
    for _ in range(epochs):
        for ix in torch.randperm(len(actions), device=device).split(256):
            x = tokens[ix]
            x = x.masked_fill((x >= 3) & (torch.rand_like(x, dtype=torch.float) < .055), 1)
            acts, roles = model(x, ends[ix])
            loss = F.cross_entropy(acts, actions[ix]) + F.cross_entropy(
                roles.transpose(1, 2), tags[ix], weight=weights)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            optimizer.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--arm", choices=("bound", "joint", "scope"), default="joint")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    start = time.perf_counter()
    rows = examples(args.arm)
    vocab, data = prepare(rows, args.device, args.arm)
    print(Counter(a for _, a, _ in rows), len(data[0]), len(vocab), flush=True)
    for seed in SEEDS:
        path = args.output / f"{args.arm}-{seed}.pt"
        if path.exists():
            raise FileExistsError(path)
        model = fit(seed, vocab, data)
        with path.open("xb") as f:
            data_out = dict(version=1, seed=seed, vocab=vocab, tags=TAGS, actions=ACTIONS,
                            state=model.state_dict())
            if args.arm == "scope":
                data_out["scope"] = True
            torch.save(data_out, f)
        print(path.name, sum(p.numel() for p in model.parameters()), "parameters",
              round(time.perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
