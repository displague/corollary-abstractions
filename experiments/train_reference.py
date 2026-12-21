"""Fit three small dialogue reference readers from generated training turns only."""

import argparse
from pathlib import Path
import time

import torch
from torch.nn import functional as F

from reference_reader import (BASIC, DIRECTORY, DISCOURSE, LINKED, LIMIT, SEEDS,
                              Reader, encode, tensorize, vocabulary)
from reference_stories import stories


def data(scenes, vocab):
    x = tensorize([encode(row.history, row.query, vocab) for row in scenes])
    y = tensorize([(row.index+1, row.actors + (-100,)*(LIMIT-len(row.actors)),
                    row.scopes + (-100,)*(LIMIT-len(row.scopes)),
                    row.requested, row.mood, row.recall, row.speaker) for row in scenes])
    return x + y


def fit(vocab, examples, seed, epochs=9, *, linked=False, discourse=False):
    device = examples[0].device
    torch.manual_seed(seed)
    model = Reader(vocab, linked=linked, discourse=discourse).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
    for _ in range(epochs):
        for ix in torch.randperm(len(examples[0]), device=device).split(128):
            ids, channel, features, mask, correct, actor, scope, who, mood, recall, speaker = (
                t[ix] for t in examples)
            # Only the word embedding is hidden. Identity links remain intact.
            hide = torch.rand(ids.shape, device=device) < .13
            ids = ids.masked_fill(hide & (ids != 0), 1)
            source, _, world, relative, wanted, status, asks, author = model(ids, channel, features, mask)
            loss = (F.cross_entropy(source, correct)
                    + F.cross_entropy(relative.flatten(0, 1), actor.flatten())
                    + F.cross_entropy(world.flatten(0, 1), scope.flatten())
                    + F.cross_entropy(wanted, who) + F.cross_entropy(status, mood)
                    + F.cross_entropy(asks, recall) + F.cross_entropy(author, speaker))
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            optimizer.step()
    return model.cpu().eval()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", type=Path)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    arm = ap.add_mutually_exclusive_group()
    arm.add_argument("--basic", action="store_true", help="use the original narrower training vocabulary")
    arm.add_argument("--linked", action="store_true", help="include preceding utterances")
    arm.add_argument("--discourse", action="store_true", help="carry a recurrent state across turns")
    opts = ap.parse_args()
    if opts.output is None:
        opts.output = (BASIC if opts.basic else LINKED if opts.linked
                       else DISCOURSE if opts.discourse else DIRECTORY)
    opts.output.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    start = time.perf_counter()
    train = list(stories(varied=not opts.basic))
    if opts.linked:
        from reference_continuations import continuations
        train.extend(continuations())
    if opts.discourse:
        from reference_exchanges import exchanges
        train.extend(exchanges())
    vocab = vocabulary(train)
    examples = tuple(x.to(opts.device) for x in data(train, vocab))
    print(len(train), "scenes", len(vocab), "tokens", flush=True)
    for seed in SEEDS:
        dest = opts.output / f"reference-{seed}.pt"
        if dest.exists():
            raise FileExistsError(dest)
        model = fit(vocab, examples, seed, linked=opts.linked, discourse=opts.discourse)
        with dest.open("xb") as f:
            torch.save({"vocab": vocab, "state": model.state_dict()}, f)
        print(dest.name, sum(p.numel() for p in model.parameters()), "parameters",
              round(time.perf_counter()-start, 2), "seconds cumulative", flush=True)


if __name__ == "__main__":
    main()
