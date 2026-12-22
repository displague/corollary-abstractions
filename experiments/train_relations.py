"""Train role readers from synthetic supervision. No conversation fixture imports."""

import argparse
from collections import Counter
from pathlib import Path
import time

import torch
from torch.nn import functional as F

from concept_reader import load as load_base
from concepts import LIMIT
from relation_examples import examples
from relation_reader import ARMS, DIRECTORY, SEEDS, Reader, encode
from relation_types import ACTIONS, CONDITIONS, NUMERALS

MARKERS = frozenset(("ziv", "zivs", "dax", "daxs", "pebs"))


def inputs(rows, device):
    vocab = {w for tokens, *_ in rows for w in tokens
             if w not in MARKERS and w not in NUMERALS and not w.isdecimal()}
    vocab = {w: i for i, w in enumerate(sorted(vocab), 4)}
    data = []
    targets = {}
    for t, act, a, b, n in rows:
        if len(t) > LIMIT or any(i < -1 or i >= len(t) for i in (a, b, n)):
            raise ValueError("Invalid training address")
        if (a >= 0 and t[a] not in MARKERS or b >= 0 and t[b] not in MARKERS
                or n >= 0 and not t[n].isdecimal()):
            raise ValueError("Invalid training marker")
        u = t.index("pebs") if act in CONDITIONS and "pebs" in t else -1
        inputs = encode(t, vocab)
        key = tuple(map(tuple, inputs))
        target = (ACTIONS.index(act), (a+1, b+1, n+1, u+1))
        if targets.setdefault(key, target) != target:
            raise ValueError(f"Conflicting labels after encoding {t}")
        data.append((*inputs, *target))
    return vocab, [torch.tensor(col, device=device) for col in zip(*data, strict=True)]


def frozen_features(model, base, rows, suffix):
    model.base_words.load_state_dict(base.lexicon.state_dict())
    model.base.load_state_dict(base.encoder.state_dict())
    words = torch.tensor([encode(t, base.vocab)[0] for t, *_ in rows], device=suffix.device)
    return torch.cat([model.frozen(x, s) for x, s in
                      zip(words.split(384), suffix.split(384), strict=True)])


def train(arm, seed, vocab, rows, data, base_dir):
    ids, ends, labels, addresses = data
    base = load_base(base_dir, "replay", seed) if arm == "transfer" else None
    torch.manual_seed(seed)
    model = Reader(arm, vocab, base.vocab if base else None).to(ids.device)
    features = frozen_features(model, base, rows, ends) if base else None
    opt = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=.003)
    torch.manual_seed(seed+100)
    for _ in range(10):
        for ix in torch.randperm(len(rows), device=ids.device).split(192):
            x = ids[ix]
            drop = torch.rand_like(x, dtype=torch.float) < .08
            x = x.masked_fill((x >= 4) & drop, 1)
            logits, pos = model(x, ends[ix], features[ix] if features is not None else None)
            loss = F.cross_entropy(logits, labels[ix]) + F.cross_entropy(pos, addresses[ix])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    parser.add_argument("--base", type=Path, default=DIRECTORY.parent / "concept-readers")
    parser.add_argument("--arms", nargs="+", choices=ARMS, default=ARMS)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    start = time.perf_counter()
    rows = examples()
    vocab, data = inputs(rows, args.device)
    print(len(rows), len(vocab), Counter(act for _, act, *_ in rows), flush=True)
    for arm in args.arms:
        for seed in SEEDS:
            path = args.output / f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            model = train(arm, seed, vocab, rows, data, args.base)
            with path.open("xb") as f:
                torch.save(dict(version=1, seed=seed, arm=arm, vocab=vocab, prior=model.prior,
                                actions=ACTIONS, state=model.state_dict()), f)
            print(path.name, sum(p.numel() for p in model.parameters()), "parameters",
                  round(time.perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
