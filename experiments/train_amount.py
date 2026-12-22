"""ADR 0074. Fit a structural control and a learned attention reader independently."""

import argparse
from hashlib import sha256
from time import perf_counter

import numpy as np
import torch

import amount_attention as reader
from qualifier_examples import examples
from train_bindings import fit


def arrays(vocab, english, n=4800):
    rows = list(examples(n))
    results = {}
    for arm in reader.ARMS:
        features = []
        targets = []
        for t, k, positions in rows:
            values, offset = reader.encode(t, vocab, english, arm)
            shifted = tuple(p-offset if p >= 0 else p for p in positions)
            if any(p >= 0 and (q < 0 or q >= len(values) or not values[q][0])
                   for p, q in zip(positions, shifted, strict=True)):
                raise ValueError("Role outside training span")
            features.append(values)
            targets.append((k, *shifted))
        x, y = (np.asarray(a, dtype="<i2") for a in (features, targets))
        counts = np.bincount(y[:, 0], minlength=len(reader.KINDS)).tolist()
        if counts != [2*n, 4*n, n, n, n, n, 2*n]:
            raise ValueError("Unexpected training balance")
        seen, conflicts = {}, set()
        for a, b in zip(x, y, strict=True):
            key, value = a.tobytes(), b.tobytes()
            if seen.setdefault(key, value) != value:
                conflicts.add(key)
        h = sha256(x.tobytes())
        h.update(y.tobytes())
        results[arm] = x, y, dict(counts=counts, distinct=len(seen), conflicts=len(conflicts),
                                  digest=h.hexdigest())
    return results


def train(device, audit_only):
    start = perf_counter()
    root = reader.DIRECTORY.parent
    files = [(a, s, reader.path(root, a, s)) for a in reader.ARMS for s in reader.SEEDS]
    if not audit_only and any(p.exists() for _, _, p in files):
        raise FileExistsError("Refusing to replace amount readers")
    ref, _ = reader.build(root, "local", reader.SEEDS[0])
    data = arrays(ref.vocab, ref.english)
    for arm, (_, _, audit) in data.items():
        print(arm, audit, flush=True)
    if audit_only:
        return
    reader.DIRECTORY.mkdir(exist_ok=True)
    for arm, seed, file in files:
        net, parent = reader.build(root, arm, seed)
        if (net.vocab, net.english) != (ref.vocab, ref.english):
            raise ValueError("Different training vocabulary")
        x, y, audit = data[arm]
        fit(net, seed, x, y, device)
        with file.open("xb") as f:
            torch.save(dict(reader.metadata(arm, seed, parent, audit["digest"]), state=net.state_dict()), f)
        saved = reader.load(root, arm, seed, audit["digest"])
        if (not torch.equal(net.external, saved.external)
                or any(not torch.equal(p, saved.get_parameter(k)) for k, p in net.named_parameters())):
            raise AssertionError("Changed reader on reload")
        print(file.name, sum(p.numel() for p in net.parameters()),
              sum(p.numel() for p in net.parameters() if p.requires_grad),
              round(perf_counter()-start, 2), "s cumulative", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    p.add_argument("--audit", action="store_true")
    args = p.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    train(args.device, args.audit)
