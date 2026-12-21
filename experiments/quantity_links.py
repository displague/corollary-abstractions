"""Learn how mentions across two turns align, independently of operand fitting."""

import argparse
from collections import Counter
from pathlib import Path
import random

import torch
from torch import nn

from quantity_reader import DIRECTORY, SEEDS, SLOTS, NUM, Text, PASS, load


def _ratio(n, d):
    return n / max(1, d)


def _near(text, p, words):
    return [float(0 <= p+d < len(text.words) and text.words[p+d] in words)
            for d in (-3, -2, -1, 1, 2, 3)]


def observe(text, prior):
    """No word IDs or raw sizes. Compare numbers by identity, words by spelling."""
    prior = prior or Text((), ())
    new = set(text.words) - {NUM}
    old = set(prior.words) - {NUM}
    a, b = len(text.values), len(prior.values)
    m = len(set(text.values) & set(prior.values))
    shared = len(new & old)
    attrs = [a/SLOTS, b/SLOTS, float(a == b), float(a == 1), float(a == 2),
             float(m > 0), float(m == a-1), _ratio(m, a), _ratio(m, b),
             _ratio(shared, len(new)), _ratio(shared, len(old)),
             len(text.words)/128, len(prior.words)/128,
             _ratio(len(text.words), len(text.words)+len(prior.words))]
    items, keys = [], []
    positions = text.positions
    for i, p in enumerate(prior.positions):
        for j, q in enumerate(positions):
            x, y = prior.values[i], text.values[j]
            if x == y:
                continue  # unchanged literals cannot name a replacement
            local = [float(x in text.values), float(y in prior.values),
                     float(i == j), float(i == 0), float(j == 0),
                     float(i == b-1), float(j == a-1), _ratio(i, b), _ratio(j, a)]
            aligned = [float(0 <= p+d < len(prior.words) and 0 <= q+d < len(text.words)
                             and prior.words[p+d] == text.words[q+d] != NUM)
                       for d in (-2, -1, 1, 2)]
            items.append([*local, *aligned, *_near(prior, p, new), *_near(text, q, old)])
            keys.append(("edit", i, j))
    return attrs, items, [("new",), PASS, *keys]


def collate(records):
    width = max(1, max(len(r[1]) for r in records))
    padded = [items + [[0.]*25] * (width-len(items)) for _, items, _ in records]
    lengths = torch.tensor([len(items) for _, items, _ in records])
    return (torch.tensor([a for a, _, _ in records]), torch.tensor(padded),
            torch.arange(width).unsqueeze(0) < lengths[:, None])


class Linker(nn.Module):
    def __init__(self):
        super().__init__()
        self.decision = nn.Sequential(nn.Linear(14, 32), nn.ReLU(), nn.Linear(32, 2))
        self.edit = nn.Sequential(nn.Linear(39, 32), nn.ReLU(), nn.Linear(32, 1))

    def forward(self, global_features, pairs, mask):
        context = global_features.unsqueeze(1).expand(-1, pairs.size(1), -1)
        scores = self.edit(torch.cat([context, pairs], -1)).squeeze(-1)
        return torch.cat([self.decision(global_features), scores.masked_fill(~mask, -1e4)], 1)

    @torch.inference_mode()
    def select(self, text, prior):
        observed = observe(text, prior)
        logits = self(*collate([observed]))[0]
        if (logits == logits.max()).sum() > 1:
            return PASS
        return observed[2][int(logits.argmax())]


class Linked:
    def __init__(self, reader, linker):
        self.reader = reader
        self.linker = linker

    def read(self, text, prior=None):
        action = self.linker.select(text, prior)
        if action[0] == "new":
            return self.reader.expression(text, prior)
        return action, -1

    def predict(self, text, prior=None):
        return self.read(text, prior)[0]


def load_link(directory, seed):
    link = Linker()
    link.load_state_dict(torch.load(directory / f"links-{seed}.pt", weights_only=True, map_location="cpu"))
    return link.eval()


def linked(directory, seed):
    return Linked(load(directory / f"mixed-{seed}.pt"), load_link(directory, seed))


def training():
    from train_quantity_reader import generate
    rng = random.Random(721)
    pool = generate()
    records, labels = [], []

    def add(q, prior, label):
        obs = observe(q, prior)
        records.append(obs)
        labels.append(obs[2].index(label))

    for row in pool:
        kind = row.labels[0]
        q = row.text
        if kind == 1:
            add(q, row.prior, ("edit", *row.labels[-2:]))
        elif kind == 2:
            add(q, row.prior, PASS)
        else:
            add(q, row.prior, ("new",))
            # A counterfactual statement can preserve as much or as little
            # surrounding context as the writer repeats. Never infer a label
            # by examining the English. Track indices as the example is made.
            i = rng.randrange(len(q.values))
            new = rng.choice([n for n in range(1, 110) if n not in q.values])
            pos = q.positions
            start = rng.randrange(pos[i]+1)
            end = rng.randrange(pos[i]+1, len(q.words)+1)
            keep = [j for j, p in enumerate(pos) if start <= p < end]
            values = tuple(new if j == i else q.values[j] for j in keep)
            snippet = list(q.words[start:end])
            # Drop some arbitrary intervening words. A position-only lookup
            # cannot reliably recognize the resulting paraphrase.
            cropped = tuple(w for w in snippet if w == NUM or rng.random() > .22)
            if len(cropped) > 1:
                add(Text(cropped, values), q, ("edit", i, keep.index(i)))
            # The next turn can be a different problem of comparable length
            # even when a few of its quantities happen to be the same.
            other = rng.choice(pool).text
            if len(other.values) >= 2:
                add(q, other, ("new",))

    return collate(records), torch.tensor(labels)


def fit(data, seed):
    inputs, labels = data
    torch.manual_seed(seed)
    model = Linker()
    opt = torch.optim.AdamW(model.parameters(), lr=.005)
    for _ in range(15):
        for ix in torch.randperm(len(labels)).split(128):
            opt.zero_grad(set_to_none=True)
            loss = nn.functional.cross_entropy(model(*(x[ix] for x in inputs)), labels[ix])
            loss.backward()
            opt.step()
    return model.eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    data = training()
    print("rows", len(data[1]), "classes", Counter(min(2, int(i)) for i in data[1]), flush=True)
    for seed in SEEDS:
        dest = args.output / f"links-{seed}.pt"
        if dest.exists():
            raise FileExistsError(dest)
        model = fit(data, seed)
        torch.save(model.state_dict(), dest)
        print(dest.name, sum(p.numel() for p in model.parameters()), "parameters", flush=True)


if __name__ == "__main__":
    main()
