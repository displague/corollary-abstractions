"""Generate annotated English and train matched taggers. No test data access."""

from __future__ import annotations

import argparse
import random
from pathlib import Path

import torch
from torch.nn.functional import cross_entropy

from rate_grammar import DIRECTORY, LABELS, LIMIT, SEEDS, Tagger, literals

EPOCHS = 7
BATCH = 192
NOUNS = {
    "rate": ("pace", "rate", "walking speed", "daily mileage", "speed", "reading rate",
             "daily distance", "mileage per day", "daily page count", "output per hour"),
    "span": ("days", "duration", "number of days", "hours", "trip length", "time",
             "weeks", "time spent walking", "number of hours", "length of the trip"),
}


def annotate(line):
    """Remove author markup before lexical normalization. Never input a label."""
    words, tags = [], []
    for part in line.split():
        role, sep, raw = part.partition("=")
        tokens = list(literals(raw if sep else part))
        for index, (word, _) in enumerate(tokens):
            words.append(word)
            tags.append(LABELS.index(role) if sep and index == 0 else 0)
    return tuple(words), tuple(tags)


def examples():
    rng = random.Random(793)
    pick = rng.choice

    def edit(role, positive=True):
        mark = role + "=" if positive else ""
        if role == "off":
            ordinal = mark + pick(("third", "fourth", "other", "5th"))
            count = mark + pick(("three", "four", "5"))
            return pick((
                f"rest every {ordinal} day", f"skip every {ordinal} day",
                f"take a break every {ordinal} day", f"took every {ordinal} day off",
                f"every {ordinal} day is a rest day", f"stop once every {count} days",
                f"take a day off every {count} days", f"have a rest every {ordinal} day",
                f"every {ordinal} day I rest", f"stay home every {ordinal} day",
            ))
        noun = pick(("my ", "the ", "our ", "")) + pick(NOUNS[role])
        verb = mark + pick(("halve", "double", "triple"))
        factor = mark + pick(("half", "twice"))
        return pick((
            f"{verb} {noun}", f"{noun} {verb}d", f"{noun} is {verb}d",
            f"{mark}doubling {noun}", f"cut {noun} in {mark}half",
            f"make {noun} {factor} what it was", f"use {factor} {noun}",
            f"at {factor} {noun}" if role == "rate" else f"for {factor} {noun}",
            pick((f"go {factor} as fast", f"walk {factor} as far each day",
                  f"travel at {factor} my normal pace", f"read {factor} as many pages per day"))
            if role == "rate" else pick((f"walk {factor} as many days", f"for {factor} as long",
                                         f"travel for {factor} the time", f"spend {factor} as long")),
        ))

    def sentence():
        prefix = pick(("", "", "what if I", "could we", "now", "suppose we", "and if I",
                       "please", "instead", "if I", "okay ,", "actually", "let's", "I only"))
        suffix = pick(("", "", "?", "instead", "please", "then", "this time", "how far is that ?"))
        a, b = rng.sample(("rate", "span", "off"), 2)
        kind = rng.randrange(12)
        if kind < 3:
            body = edit(a)
        elif kind < 6:
            body = edit(a) + pick((" and ", " , then ", " and also ", " , ")) + edit(b)
        elif kind < 9:
            yes = edit(a)
            no = edit(pick((a, b)), False)
            body = pick((f"not {no} but {yes}", f"{yes} , not {no}", f"{yes} instead of {no}",
                         f"don't {no} , {yes}", f"{yes} but do not {no}",
                         f"rather than {no} , {yes}", f"ignore {no} and {yes}"))
        elif kind == 9:
            # Only single-action retractions. Compound undo is reserved.
            body = pick(("undo=undo", "undo=cancel", "undo=scratch", "undo=forget",
                         "undo=reverse", "undo=revert", "undo=remove", "undo=discard")) + " " + pick(
                ("that", "it", "the last change", "my last edit", "the last step", "that change"))
        elif kind == 10:
            body = pick(("do not ", "don't ", "never ", "we should not ", "no need to ",
                         "why did you ", "did I ", "did you ")) + edit(a, False)
        else:
            body = pick(("keep my pace", "keep everything the same", "what is the distance",
                         "I walked three days", "tell me why", "every day is different",
                         "we have half a mile left", "how many days off", "don't undo that",
                         "the third day was warm", "a double room", "undo nothing",
                         "how far did I go", "what about the speed", "is that half the distance"))
        return " ".join((prefix, body, suffix))

    unique = {}
    for _ in range(14000):
        words, tags = annotate(sentence())
        if unique.setdefault(words, tags) != tags:
            raise ValueError(f"conflicting annotations for {words}")
        if len(words) > LIMIT:
            raise ValueError(words)
    return unique


def train(architecture, seed, rows, device):
    torch.manual_seed(seed)
    words = sorted({word for row in rows for word in row})
    vocab = {word: i for i, word in enumerate(["<pad>", "<unk>"] + words)}
    model = Tagger(vocab, architecture).to(device)
    inputs = torch.tensor([model.indices(w) for w in rows], device=device)
    targets = torch.tensor([list(y) + [-100] * (LIMIT - len(y)) for y in rows.values()], device=device)
    weights = torch.tensor([1., 5., 5., 5., 5.], device=device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.005)
    # Independent stream so both architectures see the same permutations and masks.
    stream = torch.Generator(device=device).manual_seed(seed)
    for _ in range(EPOCHS):
        for idx in torch.randperm(len(inputs), generator=stream, device=device).split(BATCH):
            x = inputs[idx]
            mask = torch.rand(x.shape, generator=stream, device=device) < .05
            x = x.masked_fill(mask & (x != 0), 1)
            loss = cross_entropy(model(x).transpose(1, 2), targets[idx], weight=weights)
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            optimizer.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DIRECTORY)
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    args = parser.parse_args()
    torch.set_num_threads(3)
    torch.backends.cudnn.deterministic = True
    rows = examples()
    print(len(rows), "distinct normalized sentences", flush=True)
    args.output.mkdir(parents=True, exist_ok=True)
    for seed in SEEDS:
        for architecture in ("gru", "bag"):
            path = args.output / f"{architecture}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            model = train(architecture, seed, rows, args.device)
            model.save(path)
            print(path.name, sum(p.numel() for p in model.parameters()), "parameters", flush=True)


if __name__ == "__main__":
    main()
