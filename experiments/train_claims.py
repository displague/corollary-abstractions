"""Train the claim readers from synthetic supervision, with no evaluation imports."""

import argparse
from collections import Counter
from pathlib import Path
import time

import torch
from torch.nn import functional as F

from claim_examples import MARKERS, examples
from claim_reader import ARMS, DIRECTORY, SEEDS, Reader, encode
from claims import KINDS, OPS
from concepts import LIMIT
from relation_types import NUMERALS


def prepare(rows, arm, device, *, markers=MARKERS):
    words = {w for t, *_ in rows for w in t
             if w not in markers and not w.isdecimal() and w not in NUMERALS}
    vocab = {} if arm == "plain" else {"<item>": 4, "<unit>": 5}
    vocab.update({w: i for i, w in enumerate(sorted(words), len(vocab)+4)})
    data = {}
    for t, kind, op, indices in rows:
        if not 0 < len(t) <= LIMIT or any(i >= len(t) or i < -1 for i in indices):
            raise ValueError("Bad training addresses")
        key = tuple(map(tuple, encode(t, vocab, "ziv", "pebs")))
        target = KINDS.index(kind), OPS.index(op), tuple(i+1 for i in indices)
        if data.setdefault(key, target) != target:
            raise ValueError(f"Conflicting masked claim {t}")
    features = [(*x, *y) for x, y in data.items()]
    return vocab, [torch.tensor(v, device=device) for v in zip(*features, strict=True)]


def train(arm, seed, vocab, data):
    ids, ends, kind, op, ptrs = data
    torch.manual_seed(seed)
    model = Reader(arm, vocab).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for _ in range(9):
        for ix in torch.randperm(len(ids), device=ids.device).split(256):
            x = ids[ix]
            drop = torch.rand_like(x, dtype=torch.float) < .06
            x = x.masked_fill((x >= (4 if arm == "plain" else 6)) & drop, 1)
            k, o, p = model(x, ends[ix])
            loss = (F.cross_entropy(k, kind[ix]) + F.cross_entropy(o, op[ix])
                    + 1.5 * F.cross_entropy(p, ptrs[ix]))
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda"))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--paired", action="store_true")
    parser.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = time.perf_counter()
    if not args.output:
        args.output = DIRECTORY.with_name("claim-pairs") if args.paired else DIRECTORY
    args.output.mkdir(exist_ok=True, parents=True)
    rows = examples(args.paired)
    print(len(rows), Counter(row[1] for row in rows), flush=True)
    for arm in args.arms:
        vocab, data = prepare(rows, arm, args.device)
        print(arm, len(vocab), len(data[0]), flush=True)
        for seed in SEEDS:
            path = args.output / f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            model = train(arm, seed, vocab, data)
            with path.open("xb") as f:
                torch.save(dict(version=1, seed=seed, arm=arm, vocab=vocab, kinds=KINDS, ops=OPS,
                                state=model.state_dict()), f)
            print(path.name, sum(p.numel() for p in model.parameters()), "parameters",
                  round(time.perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
