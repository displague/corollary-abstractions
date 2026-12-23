"""Repeat the registered fits in a NEW directory. Never download data."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import torch

from operation_reader import _label, vocabulary
import role_reader as roles


def fit(rows, directory, audit, *, arms=roles.ARMS):
    directory.mkdir(parents=True, exist_ok=False)
    samples = [roles.base.prepare(raw) for raw, _ in rows]
    if any(s is None for s in samples):
        raise ValueError("Unsupported sample")
    vocab = vocabulary([s[0] for s in samples])
    targets = torch.tensor([roles.MISSING if p is None else _label(s[0], p)
                            for (_, p), s in zip(rows, samples, strict=True)])
    records = {}
    for arm in arms:
        inputs = roles.tensors(samples, vocab, arm)
        for seed in roles.SEEDS:
            key = f"{arm}-{seed}"
            started = perf_counter()
            with torch.random.fork_rng(devices=[]):
                torch.random.default_generator.manual_seed(seed)
                model = roles.Reader(vocab, arm, seed)
                optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
                for _ in range(roles.base.EPOCHS):
                    for idx in torch.randperm(len(rows)).split(roles.base.BATCH):
                        logits = model(*(x[idx] for x in inputs))
                        loss = torch.nn.functional.cross_entropy(logits, targets[idx])
                        if not loss.isfinite():
                            raise ValueError("Nonfinite training loss")
                        optimizer.zero_grad(set_to_none=True)
                        loss.backward()
                        optimizer.step()
                path = directory / (key+".pt")
                with path.open("xb") as f:
                    torch.save(dict(format=roles.FORMAT, arm=arm, seed=seed,
                                    vocab=vocab, state=model.state_dict()), f)
                blob = path.read_bytes()
                record = dict(sha256=sha256(blob).hexdigest(), bytes=len(blob),
                              parameters=sum(p.numel() for p in model.parameters()),
                              seconds=round(perf_counter()-started, 3))
                roles.load(blob, key, record)
                records[key] = record
                print(key, record["seconds"], flush=True)
        del inputs
    return dict(format=roles.FORMAT, training=audit, weights=records, batch=roles.base.BATCH,
                epochs=roles.base.EPOCHS, torch=str(torch.__version__))


if __name__ == "__main__":
    from role_data import dataset
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.report.exists():
        raise FileExistsError(args.report)
    torch.set_num_threads(1)
    data, summary = dataset()
    print("training", len(data), summary["train_sha256"], flush=True)
    report = fit(data, args.directory, summary)
    with args.report.open("x", encoding="utf8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
