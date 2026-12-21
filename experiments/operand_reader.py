"""Choose a pair of numeric mentions. Mask digits, retain ordinary words."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

import torch
from torch import nn

from word_problem_pairs import rows

RESULTS = Path(__file__).parent / "results"
REPORT = RESULTS / "operand_reader.json"
SEEDS = (11, 23, 47)


def partition(records):
    groups = defaultdict(set)
    count = 0
    for words, pair in records:
        groups[words].add(pair)
        count += 1
    train, test = [], []
    conflicts = 0
    for words, labels in sorted(groups.items()):
        if len(labels) != 1:
            conflicts += 1
            continue
        digest = sha256(" ".join(words).encode()).digest()
        bucket = int.from_bytes(digest, "big") % 5
        (train if bucket else test).append((words, next(iter(labels))))
    return train, test, dict(eligible=count, groups=len(groups), conflicts=conflicts,
                             training=len(train), evaluation=len(test))


def vocabulary(train):
    counts = Counter(w for words, _ in train for w in words)
    return {w: n for n, w in enumerate(sorted(w for w, c in counts.items() if c >= 2), 2)}


def choices(words):
    return list(combinations(range(words.count("<num>")), 2))


def encode(sentences, vocab):
    """Encode words and all candidate indices, independent of the solution."""
    indices, candidates = [], []
    for words in sentences:
        if not 1 <= len(words) <= 128:
            raise ValueError("Expected 1 to 128 tokens")
        positions = [i for i, w in enumerate(words) if w == "<num>"]
        if len(positions) < 2:
            raise ValueError("Expected at least two numeric mentions")
        indices.append([vocab.get(w, 1) for w in words] + [0] * (128 - len(words)))
        candidates.append(list(combinations(positions, 2)))
    # Unused candidates are masked in the loss and the maximum.
    width = max(map(len, candidates))
    return torch.tensor(indices), torch.tensor([row + [(-1, -1)] * (width - len(row)) for row in candidates])


class Reader(nn.Module):
    def __init__(self, vocab, architecture):
        super().__init__()
        self.architecture, self.vocab = architecture, vocab
        self.embed = nn.Embedding(len(vocab) + 2, 16, padding_idx=0)
        if architecture in {"gru", "positions"}:
            self.encoder = nn.GRU(16, 24, batch_first=True, bidirectional=True)
        elif architecture == "window":
            self.encoder = nn.Sequential(nn.Linear(64, 48), nn.ReLU())
        else:
            raise ValueError(architecture)
        self.head = nn.Linear(48, 1, bias=False)

    def forward(self, ids, pairs):
        if self.architecture == "positions":
            ids = ids.masked_fill((ids != 0) & (ids != self.vocab["<num>"]), 1)
        emb = self.embed(ids)
        if self.architecture in {"gru", "positions"}:
            hidden, _ = self.encoder(emb)
        else:
            padded = nn.functional.pad(emb, (0, 0, 2, 2))
            hidden = self.encoder(torch.cat([padded[:, i:i+ids.shape[1]] for i in (0, 1, 3, 4)], -1))
        scores = self.head(hidden).squeeze(-1)
        i, j = pairs.unbind(-1)
        sums = scores.gather(1, i.clamp(min=0)) + scores.gather(1, j.clamp(min=0))
        return sums.masked_fill(i < 0, -torch.inf)

    @torch.inference_mode()
    def select(self, sentences):
        scores = self(*encode(sentences, self.vocab))
        return [choices(words)[index] for words, index in zip(sentences, scores.argmax(1).tolist(), strict=True)]

    def save(self, path):
        torch.save(dict(architecture=self.architecture, vocab=self.vocab, state=self.state_dict()), path)


def load(path):
    bundle = torch.load(path, map_location="cpu", weights_only=True)
    reader = Reader(bundle["vocab"], bundle["architecture"])
    reader.load_state_dict(bundle["state"])
    return reader.eval()


def fit(train, architecture, seed, device):
    torch.manual_seed(seed)
    model = Reader(vocabulary(train), architecture).to(device)
    x, p = (t.to(device) for t in encode([words for words, _ in train], model.vocab))
    y = torch.tensor([choices(words).index(label) for words, label in train], device=device)
    opt = torch.optim.AdamW(model.parameters(), lr=.005)
    stream = torch.Generator().manual_seed(seed)
    for _ in range(12):
        for idx in torch.randperm(len(train), generator=stream).split(64):
            opt.zero_grad(set_to_none=True)
            loss = nn.functional.cross_entropy(model(x[idx], p[idx]), y[idx])
            loss.backward()
            opt.step()
    return model.cpu().eval()


def metrics(test, predictions):
    matched = [y for (_, y), pred in zip(test, predictions, strict=True) if pred == y]
    return {"correct": len(matched), "outside_first_two": sum(y != (0, 1) for y in matched),
            "nonadjacent": sum(j != i+1 for i, j in matched)}


def baselines(train, test):
    frequent = defaultdict(Counter)
    for words, pair in train:
        frequent[words.count("<num>")][pair] += 1
    sets = [choices(words) for words, _ in test]
    modes = []
    for words, _ in test:
        counts = frequent[words.count("<num>")]
        modes.append(min(counts, key=lambda pair: (-counts[pair], pair), default=(0, 1)))
    return {
        "uniform_expected_correct": round(sum(1/len(c) for c in sets), 3),
        "first_two": metrics(test, [c[0] for c in sets]),
        "last_two": metrics(test, [c[-1] for c in sets]),
        "frequent_by_count": metrics(test, modes),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--path", type=Path)
    parser.add_argument("--weights", type=Path, default=RESULTS / "operand-reader")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--positions-only", action="store_true", help="Add the follow-up control to an existing run")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.train and args.positions_only:
        parser.error("Choose fresh training or the follow-up control alone")
    if args.check and args.write:
        parser.error("Choose --check or --write")
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    train, test, report = partition(rows(args.path))
    if not train or not test:
        raise ValueError("Empty split")
    report["in_train_vocabulary"] = len(vocabulary(train))
    report["reference"] = metrics(test, [y for _, y in test])
    report["controls"] = baselines(train, test)
    report["readers"] = {}
    print(report, flush=True)
    paths = {(arch, seed): args.weights / f"{arch}-{seed}.pt"
             for seed in SEEDS for arch in ("gru", "window", "positions")}
    if args.train or args.positions_only:
        args.weights.mkdir(parents=True, exist_ok=True)
        to_fit = {k: p for k, p in paths.items() if args.train or k[0] == "positions"}
        for path in to_fit.values():
            if path.exists():
                raise FileExistsError(path)
        for (arch, seed), path in to_fit.items():
            fit(train, arch, seed, args.device).save(path)
    predictions = {}
    for (arch, seed), path in paths.items():
        reader = load(path)
        if reader.architecture != arch or reader.vocab != vocabulary(train):
            raise ValueError(f"Different model or vocabulary for {path}")
        guesses = reader.select([words for words, _ in test])
        predictions[arch, seed] = guesses
        result = metrics(test, guesses)
        result["parameters"] = sum(p.numel() for p in reader.parameters())
        result["sha256"] = sha256(path.read_bytes()).hexdigest()
        report["readers"][path.stem] = result
        print(path.name, result["correct"], result["outside_first_two"], result["nonadjacent"])
    for seed in SEEDS:
        for name, control in (("first_two", [(0, 1)] * len(test)), ("positions", predictions["positions", seed])):
            outcomes = Counter((a == gold, b == gold) for a, b, (_, gold) in
                               zip(predictions["gru", seed], control, test, strict=True))
            report["readers"][f"gru-{seed}"]["against_" + name] = {
                "wins": outcomes[True, False], "losses": outcomes[False, True]}
    encoded = json.dumps(report, indent=2) + "\n"
    if args.check and REPORT.read_text(encoding="utf-8") != encoded:
        raise SystemExit("Outdated operand results or different checkpoint bytes")
    if args.write:
        REPORT.write_bytes(encoded.encode())


if __name__ == "__main__":
    main()
