"""Training only. Neither benchmark dialogue nor the chat router is imported."""

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import random

import torch
from torch.nn import functional as F

import operand_reader
from word_problem_pairs import rows
from quantity_examples import labeled
from quantity_reader import DIRECTORY, SEEDS, NUM, SLOTS, Text, Reader, batch, parse

IGNORE = -100
EMPTY = (IGNORE,)*7


@dataclass(frozen=True)
class Row:
    text: Text
    prior: Text | None
    labels: tuple


def exchange(rng, old):
    """Construct edits from question mentions without asking a parser to label them."""
    slot = rng.randrange(len(old.values))
    before = old.values[slot]
    after = rng.choice([i for i in range(2, 101) if i not in old.values])
    style = rng.randrange(10)
    if style < 2:
        # Same wording, different value. Use a complete restatement in both
        # directions so that overlap of most words alone is insufficient.
        return Row(old.update(slot, after), old, (*EMPTY[:5], slot, slot))
    p = old.positions[slot]
    tail = old.words[p+1:p+1+rng.randint(1, 3)]
    tail = tail[:tail.index(NUM)] if NUM in tail else tail
    noun = " ".join(tail)
    if style < 6:
        line = rng.choice((f"change {before} to {after}", f"{after} {noun} not {before}",
                           f"I meant {after} instead of {before}", f"replace {before} with {after} {noun}",
                           f"it's {after} not {before}", f"where I said {before} use {after}"))
    elif tail:
        line = rng.choice((f"actually {after} {noun}", f"make that {after} {noun}",
                           f"what if it were {after} {noun}", f"sorry there were {after} {noun} instead",
                           f"{after} {noun} please", f"change the {noun} to {after}",
                           f"there are really {after} {noun}", f"let's use {after} {noun}"))
    else:
        line = f"change {before} to {after}"
    edit = parse(line)
    return Row(edit, old, (*EMPTY[:5], slot, edit.values.index(after)))


def generate(real=True):
    rng = random.Random(9182)
    stories = [(parse(q), program, target) for q, program, target in labeled()]
    positives = [s for s in stories if s[1][0] == "new"]
    if real:
        training, _, _ = operand_reader.partition(rows())
        # Magnitudes are freshly relabeled. Only equality with later turns
        # matters. Dropping 'dozen' avoids moving frozen digit-only pointers.
        weak = [(Text(words, tuple(rng.sample(range(2, 101), words.count(NUM)))),
                 ("new", *pair, -1), -1) for words, pair in training if "dozen" not in words]
        if len(weak) != 675:
            raise ValueError("Unexpected training partition")
    else:
        weak = rng.choices(positives, k=675)
    data = []
    # Hold the budget and generated examples fixed across conditions.
    rng = random.Random(110)
    for q, program, target in stories + weak:
        prior = rng.choice(positives)[0] if rng.random() < .8 else None
        if program[0] == "pass":
            data.append(Row(q, prior, (2, *EMPTY[1:])))
            continue
        _, i, j, d = program
        natural = target == -1
        # A worked first product cannot license an operation or final answer.
        data.append(Row(q, prior, (IGNORE if natural else 0, i, j,
                                   IGNORE if natural else d+1,
                                   IGNORE if natural else target, IGNORE, IGNORE)))
        correction = exchange(rng, q)
        data.append(Row(correction.text, q, (1, *correction.labels[1:])))
    rng = random.Random(667)
    for _ in range(600):
        q = rng.choice(positives)[0]
        n = rng.randint(1, 50)
        prompt = rng.choice((f"I have {n} friends", f"tell me a story about {n} friends",
                             f"please forget {n}", f"it should be {n}", f"I counted {n}",
                             f"can you give me {n} examples", f"why is it {n}", f"are you {n}"))
        data.append(Row(parse(prompt), q, (2, *EMPTY[1:])))
    return data


def tensors(data, device):
    counts = Counter(w for r in data for w in r.text.words)
    vocab = {w: i for i, w in enumerate(sorted(w for w, c in counts.items() if c >= 2), 2)}
    inputs = batch([(r.text, r.prior) for r in data], vocab)
    labels = torch.tensor([r.labels for r in data], device=device)
    return vocab, tuple(x.to(device) for x in inputs), labels


def cost(pred, y, mask):
    action, factors, divisor, target, slot, value = pred
    # Learn a set of two factor pointers without privileging their order.
    positives = y[:, 1] != IGNORE
    truth = F.one_hot(y[:, 1:3].clamp(min=0), SLOTS).sum(1).float()
    take = (mask & positives[:, None]).float()
    raw = F.binary_cross_entropy_with_logits(factors, truth, reduction="none")
    loss = 2 * (raw*take).sum() / take.sum().clamp(min=1)
    for logits, column in ((action, 0), (divisor, 3), (target, 4), (slot, 5), (value, 6)):
        labels = y[:, column]
        loss += F.cross_entropy(logits, labels, reduction="sum") / (labels != IGNORE).sum().clamp(min=1)
    return loss


def fit(data, seed):
    vocab, inputs, labels = data
    torch.manual_seed(seed)
    model = Reader(vocab).to(labels.device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
    stream = torch.Generator().manual_seed(seed)
    for _ in range(10):
        for ix in torch.randperm(len(labels), generator=stream).split(128):
            x = tuple(t[ix] for t in inputs)
            ids = x[0]
            drop = torch.rand(ids.shape, device=ids.device) < .25
            x = (ids.masked_fill(drop & (ids != vocab[NUM]) & (ids != 0), 1), *x[1:])
            optimizer.zero_grad(set_to_none=True)
            loss = cost(model(*x), labels[ix], x[2] >= 0)
            loss.backward()
            optimizer.step()
    return model.cpu().eval()


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--output", type=Path, default=DIRECTORY)
    arg.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    opts = arg.parse_args()
    opts.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    for mode in ("mixed", "generated"):
        data = generate(mode == "mixed")
        arrays = tensors(data, opts.device)
        print(mode, len(data), "turns", len(arrays[0]), "words", flush=True)
        for seed in SEEDS:
            dest = opts.output / f"{mode}-{seed}.pt"
            if dest.exists():
                raise FileExistsError(dest)
            model = fit(arrays, seed)
            model.save(dest)
            print(dest.name, sum(p.numel() for p in model.parameters()), "parameters", flush=True)


if __name__ == "__main__":
    main()
