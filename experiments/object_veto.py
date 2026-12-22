"""Learn a separate veto while keeping both role and predicate readers frozen."""

import argparse
from pathlib import Path
import time

import torch
from torch import nn

from object_reader import DIRECTORY, SEEDS, Panel, encode
from object_roles import Reading


class Veto(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.words = nn.Embedding(len(vocab)+3, 16, padding_idx=0)
        self.context = nn.Conv1d(16, 32, 3, padding=1)
        self.decision = nn.Linear(32, 1)

    def forward(self, x):
        h = self.context(self.words(x).transpose(1, 2))
        return self.decision(h.relu().amax(-1)).flatten()

    @torch.inference_mode()
    def reject(self, turn):
        ids, _ = encode(turn.tokens, self.vocab)
        return self(torch.tensor([ids])).sigmoid().item() >= .95


class Guarded:
    def __init__(self, directory):
        self.panel = Panel(directory, "bound")
        self.checks = []
        for seed in SEEDS:
            ck = torch.load(directory / f"veto-{seed}.pt", map_location="cpu", weights_only=True)
            if (ck["version"], ck["seed"]) != (1, seed):
                raise ValueError("Incompatible veto")
            net = Veto(ck["vocab"])
            net.load_state_dict(ck["state"])
            self.checks.append(net.eval())
        self.models = self.panel.models + self.checks

    def classify(self, turn):
        if all(check.reject(turn) for check in self.checks):
            return Reading("pass", ())
        return self.panel.classify(turn)


def main():
    from object_scope_examples import examples as negatives
    from train_objects import MARKERS, examples
    from relation_types import NUMERALS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda"))
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(2)
    start = time.perf_counter()
    rows = [(t, 0) for t, a, _ in examples() if a != "pass"]
    rows.extend((t, 1) for t, *_ in negatives())
    words = {w for t, _ in rows for w in t if w not in NUMERALS and w not in MARKERS and not w.isdecimal()}
    vocab = {w: i for i, w in enumerate(sorted(words), 3)}
    labels = {}
    for t, y in rows:
        key = tuple(encode(t, vocab)[0])
        if labels.setdefault(key, y) != y:
            raise ValueError("Conflicting scope supervision")
    x = torch.tensor(list(labels), device=args.device)
    y = torch.tensor(list(labels.values()), device=args.device, dtype=torch.float)
    print(len(labels), sum(labels.values()), "negative")
    for seed in SEEDS:
        path = args.output / f"veto-{seed}.pt"
        if path.exists():
            raise FileExistsError(path)
        torch.manual_seed(seed)
        net = Veto(vocab).to(args.device)
        opt = torch.optim.AdamW(net.parameters(), lr=.006)
        for _ in range(10):
            for ix in torch.randperm(len(x), device=args.device).split(256):
                loss = nn.functional.binary_cross_entropy_with_logits(net(x[ix]), y[ix])
                opt.zero_grad(set_to_none=True)
                loss.backward()
                opt.step()
        with path.open("xb") as f:
            torch.save(dict(version=1, seed=seed, state=net.cpu().state_dict(), vocab=vocab), f)
        print(path.name, sum(p.numel() for p in net.parameters()), round(time.perf_counter()-start, 1))


if __name__ == "__main__":
    main()
