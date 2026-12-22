"""ADR 0070. Fit paired readers from identical initial states, without reading evaluation data."""

import argparse
from copy import deepcopy
from time import perf_counter

import numpy as np
import torch

from label_binding import build
from scope_examples import arrays
from measurement_reader import ARMS, DIRECTORY, SEEDS, identity, load, path
from train_bindings import fit

# Tensor digests registered before fitting in ADR 0070.
EXPECTED = {
    "passage": "ce75b6d705d563cb739d21be4fd3e4cbfd29b30af4593d36b2fdaf800107e6fd",
    "measurement": "520b309b6284abce89a2016925ac815def0b7f676c12881dd3f8e1e664b3ff7b",
}


def verify(data):
    if {k: d["digest"] for k, (_, _, d) in data.items()} != EXPECTED:
        raise ValueError("Different training tensors from ADR 0070")
    a, b = (data[arm] for arm in ARMS)
    x, y, audit = a
    u, v, other = b
    if (audit["counts"] != [19200, 19200, 4800, 4800, 4800, 4800] or
            audit["counts"] != other["counts"] or not np.array_equal(y[:, 0], v[:, 0])):
        raise ValueError("Mismatched class labels")
    moved = y[:, 0] >= 2
    if (not np.array_equal((x != u).any(axis=(1, 2)), moved) or
            not np.array_equal((y != v).any(axis=1), moved)):
        raise ValueError("Unexpected paired inputs or role addresses")


def train(device, audit_only):
    start = perf_counter()
    root = DIRECTORY.parent
    if not audit_only and any(path(root, arm, s).exists() for arm in ARMS for s in SEEDS):
        raise FileExistsError("Refusing to overwrite scope readers")
    ref, _ = build(root, "frozen", SEEDS[0])
    data = arrays(ref.vocab, ref.english)
    verify(data)
    for arm, (_, _, record) in data.items():
        print(arm, record, flush=True)
    if audit_only:
        return
    DIRECTORY.mkdir(exist_ok=True)
    for seed in SEEDS:
        initial, parent = build(root, "frozen", seed)
        if (initial.vocab, initial.english) != (ref.vocab, ref.english):
            raise ValueError("Changed dictionaries")
        for arm, (x, y, audit) in data.items():
            model = deepcopy(initial)
            fit(model, seed, x, y, device)
            if (not torch.equal(initial.external, model.external) or
                    any(not torch.equal(p, initial.get_parameter(k))
                        for k, p in model.named_parameters() if not p.requires_grad)):
                raise AssertionError("Frozen features changed")
            file = path(root, arm, seed)
            meta = identity(arm, seed, parent, audit["digest"])
            with file.open("xb") as out:
                torch.save(dict(meta, state=model.state_dict()), out)
            restored = load(root, arm, seed, audit["digest"])
            if (any(not torch.equal(p, restored.get_parameter(k)) for k, p in model.named_parameters())
                    or not torch.equal(model.external, restored.external)):
                raise AssertionError("Failed to reproduce reader from disk")
            params = sum(p.numel() for p in model.parameters() if p.requires_grad)
            print(file.name, params, round(perf_counter()-start, 2), "s cumulative", flush=True)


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
