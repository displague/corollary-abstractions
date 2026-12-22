"""Train two paired seven-class readers from identical random heads. See ADR 0071."""

import argparse
from copy import deepcopy
from hashlib import sha256
from time import perf_counter

import numpy as np
import torch

from qualifier_examples import examples
from qualifier_reader import ARMS, DIRECTORY, KINDS, SEEDS, build, encode, load, metadata, path
from train_bindings import fit


def arrays(vocab, english, n=4800):
    rows = list(examples(n))
    y = np.asarray([[k, *roles] for _, k, roles in rows], dtype="<i2")
    counts = np.bincount(y[:, 0], minlength=len(KINDS)).tolist()
    if counts != [2*n, 4*n, n, n, n, n, 2*n]:
        raise ValueError("Unbalanced paired training")
    out = {}
    for arm in ARMS:
        x = np.asarray([encode(turn, vocab, english, arm) for turn, _, _ in rows], dtype="<i2")
        seen, conflicts = {}, set()
        for sample, target in zip(x, y, strict=True):
            key, label = sample.tobytes(), target.tobytes()
            if seen.setdefault(key, label) != label:
                conflicts.add(key)
        h = sha256(x.tobytes())
        h.update(y.tobytes())
        out[arm] = x, y, dict(counts=counts, distinct=len(seen), conflicts=len(conflicts), digest=h.hexdigest())
    a, b = (out[k][0] for k in ARMS)
    if np.any(a[:, :, -1]) or not np.array_equal(a[:, :, :-1], b[:, :, :-1]) or not b[:, :, -1].any(1).all():
        raise ValueError("Unexpected input intervention")
    return out


def train(device, audit_only):
    start = perf_counter()
    root = DIRECTORY.parent
    if not audit_only and any(path(root, a, s).exists() for a in ARMS for s in SEEDS):
        raise FileExistsError("Refusing to overwrite qualifier readers")
    ref, _ = build(root, SEEDS[0])
    data = arrays(ref.vocab, ref.english)
    for arm, (_, _, record) in data.items():
        print(arm, record, flush=True)
    if audit_only:
        return
    DIRECTORY.mkdir(exist_ok=True)
    for seed in SEEDS:
        initial, parent = build(root, seed)
        if (initial.vocab, initial.english) != (ref.vocab, ref.english):
            raise ValueError("Lexicons differ across seeds")
        for arm, (x, y, audit) in data.items():
            net = deepcopy(initial)
            fit(net, seed, x, y, device)
            if (not torch.equal(net.external, initial.external)
                    or any(not torch.equal(p, initial.get_parameter(k))
                           for k, p in net.named_parameters() if not p.requires_grad)):
                raise AssertionError("Changed encoder or external vocabulary")
            file = path(root, arm, seed)
            with file.open("xb") as f:
                torch.save(dict(metadata(arm, seed, parent, audit["digest"]), state=net.state_dict()), f)
            other = load(root, arm, seed, audit["digest"])
            if (not torch.equal(net.external, other.external)
                    or any(not torch.equal(p, other.get_parameter(k)) for k, p in net.named_parameters())):
                raise AssertionError("Different reader after loading")
            print(file.name, sum(p.numel() for p in net.parameters()),
                  sum(p.numel() for p in net.parameters() if p.requires_grad),
                  round(perf_counter()-start, 2), "s cumulative", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    train(args.device, args.audit)


if __name__ == "__main__":
    main()
