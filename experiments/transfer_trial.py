"""Test transfer only on uncertain reports. No changes to production readers."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import torch
from torch import nn
from torch.nn.functional import cross_entropy

from transfer_views import (BUDGETS, RELIABILITY, controls, dataset, expected_accuracy,
                            family_scores, likelihood)

SEEDS = 11, 23, 47
ARMS = ("independent", "double", "paired", "shuffled", "unrelated", "random_frozen",
        "frozen", "joint", "sequential", "alternating", "replay", "distill", "selective")
STEPS, BATCH = 32, 16
HERE = Path(__file__).resolve().parent
SPEC = "withdrawn-mention/1:4-signs:8:8:2:episode-local"
SOURCE_FILES = ("paired_episodes.py", "transfer_views.py", "transfer_trial.py")


class Reader(nn.Module):
    """A complete, individually deployable input layer, core and classifier."""
    def __init__(self):
        super().__init__()
        self.root = nn.Linear(4, 8)
        self.core = nn.Linear(8, 8)
        self.head = nn.Linear(8, 2)

    def forward(self, x, isolate=False):
        z = self.root(x).tanh()
        if isolate:
            # Stop the sensor gradient on the shared weights only. Its input
            # layer still needs the Jacobian of the core with respect to z.
            z = nn.functional.linear(z, self.core.weight.detach(), self.core.bias.detach())
        else:
            z = self.core(z)
        return self.head(z.tanh())


def fingerprint(state, core):
    digest = sha256()
    for key, tensor in sorted(state.items()):
        if key.startswith("core.") == core:
            digest.update(key.encode())
            digest.update(bytes(tensor.contiguous().view(torch.uint8).flatten().tolist()))
    return digest.hexdigest()


def restore(path, contract):
    item = torch.load(path, map_location="cpu", weights_only=True)
    state = item["state"]
    if item["contract"] != contract or contract.get("spec") != SPEC:
        raise ValueError("incompatible view, task, data or training recipe")
    if [fingerprint(state, part) for part in (True, False)] != item["hashes"]:
        raise ValueError("core or adapter changed")
    reader = Reader()
    reader.load_state_dict(state, strict=True)
    return reader.eval()


def save(path, reader, contract):
    state = reader.state_dict()
    item = {"contract": contract, "state": state,
            "hashes": [fingerprint(state, part) for part in (True, False)]}
    with path.open("xb") as fp:
        torch.save(item, fp)
    return restore(path, contract)


def batches(indices, seed, n=STEPS):
    gen = torch.Generator().manual_seed(seed)
    return torch.tensor(indices)[torch.randint(len(indices), (n, BATCH), generator=gen)]


def optimize(readers, losses):
    params = dict.fromkeys(p for model in readers for p in model.parameters() if p.requires_grad)
    opt = torch.optim.Adam(list(params), lr=.03)
    for loss in losses:
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()


def train_one(model, x, y, indices):
    optimize([model], (cross_entropy(model(x[i]), y[i]) for i in indices))


def fit(arm, initial, specialist, views, gold, src, dst, source, target, seed):
    """Return source and target readers. Each arm starts afresh at each budget."""
    ref = views["gold"]
    old, new = deepcopy(specialist), deepcopy(initial[dst])
    a = batches(source, seed + 100)
    b = batches(target, seed + 200, STEPS * (1 + (arm == "double"))) if target else []
    if arm in ("paired", "shuffled", "unrelated"):
        inputs = views["gold" if arm == "paired" else arm]
        # The only extra supervision is a vote from the other view, paired
        # with an unlabeled target observation. Never index test labels.
        votes = likelihood(inputs[src][source], src)
        train_one(new, inputs[dst][source], votes, batches(range(len(source)), seed + 100))
    if arm in ("frozen", "random_frozen"):
        new.core = old.core if arm == "frozen" else deepcopy(initial[src].core)
        new.core.requires_grad_(False)
    if arm in ("joint", "selective"):
        old = deepcopy(initial[src])
        new.core = old.core

        def loss(view, model, idx):
            logits = model(ref[view][idx], isolate=arm == "selective" and view == "sensor")
            return cross_entropy(logits, gold[idx])

        def joint_losses():
            for step, i in enumerate(a):
                first = loss(src, old, i)
                yield (first + loss(dst, new, b[step])) / 2 if target else first

        optimize([old, new], joint_losses())
        return old, new
    if arm in ("sequential", "alternating", "replay", "distill"):
        new.core = old.core
    if arm in ("alternating", "replay", "distill") and target:
        pool = source if arm == "alternating" else source[:16]
        x = ref[src][pool]
        if arm == "distill":
            with torch.no_grad():
                labels = specialist(x).softmax(dim=-1)
        else:
            labels = gold[pool]

        def alternating_losses():
            for i, j in zip(batches(range(len(pool)), seed + 300), b, strict=True):
                yield cross_entropy(old(x[i]), labels[i])
                yield cross_entropy(new(ref[dst][j]), gold[j])

        optimize([old, new], alternating_losses())
    elif target:
        train_one(new, ref[dst], gold, b)
    return old, new


@torch.no_grad()
def score(reader, x, y, families):
    return family_scores(reader(x).argmax(dim=1), y, families)


def run(seed, folder, code):
    views, gold, target, source, families, digest = dataset(seed)
    torch.manual_seed(seed)
    initial = {k: Reader() for k in RELIABILITY}
    ref = views["gold"]
    test = slice(-len(families), None)
    result = {"data": digest, "controls": {}, "source": {}, "targets": {}, "expected": {}}
    for src, dst in (("text", "sensor"), ("sensor", "text")):
        result["controls"][src] = controls(src, ref[src][test], gold[test], families)
        base = deepcopy(initial[src])
        train_one(base, ref[src], gold, batches(source, seed + 100))
        result["source"][src] = score(base, ref[src][test], gold[test], families)
        records = result["targets"][dst] = {}
        population = result["expected"][dst] = {}
        for arm in ARMS:
            records[arm] = []
            population[arm] = []
            for budget in BUDGETS:
                old, new = fit(arm, initial, base, views, gold, src, dst, source, target[:budget], seed)
                scores = []
                accuracy = []
                for view, model in ((dst, new), (src, old)):
                    x, y = ref[view][test], gold[test]
                    counts = score(model, x, y, families)
                    path = folder / f"{seed}-{dst}-{arm}-{budget}-{view}.pt"
                    contract = dict(spec=SPEC, seed=seed, target=dst, arm=arm, budget=budget,
                                    view=view, data=digest, code=code, scores=counts)
                    restored = save(path, model, contract)
                    if score(restored, x, y, families) != counts:
                        raise ValueError(f"reload mismatch for {path.name}")
                    scores.extend(counts)
                    with torch.no_grad():
                        exact = expected_accuracy(lambda x: restored(x).argmax(1), view)
                    accuracy.append(round(exact, 8))
                records[arm].append(scores)
                population[arm].append(accuracy)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory for standalone CPU checkpoints")
    parser.add_argument("--write", action="store_true", help="update tracked counts")
    args = parser.parse_args()
    torch.set_num_threads(1)
    start = perf_counter()
    code = {name: sha256((HERE / name).read_text(encoding="utf-8").encode()).hexdigest()
            for name in SOURCE_FILES}
    args.directory.mkdir(parents=True, exist_ok=False)
    runs = {seed: run(seed, args.directory, code) for seed in SEEDS}
    optimal = {v: round(expected_accuracy(lambda x: likelihood(x, v), v), 8) for v in RELIABILITY}
    report = dict(spec=SPEC, code=code, budgets=BUDGETS, optimal=optimal,
                  columns=["target_bead", "target_wagon", "source_bead", "source_wagon"],
                  per_family=96, seeds=runs)
    output = json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n"
    (args.directory / "results.json").write_bytes(output.encode())
    if args.write:
        (HERE / "results" / "transfer_trial.json").write_bytes(output.encode())
    files = list(args.directory.glob("*.pt"))
    print(f"{len(files)} reloaded CPU readers, {sum(f.stat().st_size for f in files)} bytes, "
          f"{perf_counter()-start:.3f}s, torch {torch.__version__}")


if __name__ == "__main__":
    main()
