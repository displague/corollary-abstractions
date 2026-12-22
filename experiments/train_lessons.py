"""Learn from synthetic word lessons and non-endorsed alternatives."""

import argparse
from collections import Counter
import hashlib
import json
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from lesson_reader import ACTIONS, DIRECTORY, SEEDS, Reader, encode
from owned import request
from scope_reader import DIRECTORY as SCOPE, load as frozen

# No test meaning is used as either word of an equivalence in training.
PAIRS = (("brams", "quors"), ("dorin", "ferl"), ("storp", "veeks"), ("trels", "hune"))
HIDDEN = {w for pair in PAIRS for w in pair} | {"says", "thinks", "riva", "sion", "ziv", "pebs"}


def examples(n=12500):
    rng = Random(5831)
    pick = rng.choice
    data = {}

    def add(text, act):
        if rng.random() < .75:
            text = text[0].upper()+text[1:]
        if rng.random() < .12:
            text = text.lower()
        t = request(text)
        if not t or t.quantities:
            raise ValueError(text)
        slots = (-100, -100)
        if act == "teach":
            i, j = sorted(t.tokens.index(word) for word in pair)
            slots = (i, j)
        y = (ACTIONS.index(act), *slots)
        if data.setdefault(t, y) != y:
            raise ValueError(f"Contradictory labels for {text}")

    for _ in range(n):
        pair = pick(PAIRS)
        q = pick(("", "", "", "'", '"'))
        a, b = [q+w+q for w in pair]
        if rng.random() < .5:
            a, b = b, a
        start = pick(("", "", "", "here, ", "in our language, ", "for this chat, ",
                      "around here ", "in this story, ", "in our game, ", "where i live, ",
                      "in my notes ", "from now on, ", "just so you know, ", "for today, ",
                      "in my dialect, ", "by the way, ", "for this project ", "in my world, "))
        end = pick(("", "", "", " here", " in this conversation", " in my dialect",
                    " in our group", " in our story", " to me", " for now", " in this game"))
        body = pick((f"{a} means {b}", f"{a} is another word for {b}", f"i use {a} to mean {b}",
                     f"{a} has the same meaning as {b}", f"we say {a} for {b}",
                     f"{a} is our way of saying {b}", f"{a} is a synonym for {b}",
                     f"the word {a} means {b}", f"when i say {a}, i mean {b}",
                     f"by {a} i mean {b}", f"we use {a} instead of {b}",
                     f"{a} and {b} mean the same thing", f"{a} stands for {b}",
                     f"{a} is shorthand for {b}", f"the meaning of {a} is {b}",
                     f"{a} is what we call {b}", f"{a} is how we say {b}",
                     f"our word for {a} is {b}", f"{a} is equivalent to {b}",
                     f"{a} translates to {b}", f"i mean {b} when i use {a}",
                     f"the word for {b} is {a}", f"i'll use {a} for {b}"))
        explicit = pick((body, body, body, f"treat {a} as {b}", f"take {a} to mean {b}",
                         f"remember that {body}", f"read {a} as {b}", f"let {a} mean {b}",
                         f"use {a} as another word for {b}", f"let's use {a} for {b}",
                         f"i want {a} to mean {b}", f"remember, {body}"))
        add(start+explicit+end+pick(("", ".", ".", "!")), "teach")
        question = pick((f"does {a} mean {b}", f"is {a} another word for {b}",
                         f"is it true that {body}", f"do you think {body}", f"{body}, right",
                         f"can you tell me if {body}", f"is {a} short for {b}", body,
                         f"what if {body}", f"did i tell you that {body}"))
        add(start+question+end+"?", "question")
        deny = pick((f"{a} doesn't mean {b}", f"{a} does not stand for {b}",
                     f"it's wrong to say {body}", f"don't assume {body}", f"it's not true that {body}",
                     f"{a} is not another word for {b}", f"{a} never means {b}",
                     f"i don't use {a} to mean {b}", f"don't take {a} to mean {b}",
                     f"i never said {body}", f"don't use {a} for {b}", f"{body}, which is false",
                     f"i reject the idea that {body}", f"{a} and {b} have different meanings"))
        add(start+deny+end+".", "deny")
        uncertain = pick((f"i'm not sure whether {body}", f"i think {body}", f"it might be that {body}",
                          f"i wonder if {body}", f"maybe {body}", f"{a} might mean {b}",
                          f"{a} could be another word for {b}", f"suppose {body}", f"imagine {body}",
                          f"if {body}, that would help", f"{a} may mean {b}",
                          f"{body}, but i might be wrong", f"i suspect {body}", f"perhaps {body}"))
        add(start+uncertain+end+".", "uncertain")
        who = pick(("Riva", "Sion", "my friend", "the teacher", "someone", "a friend of mine"))
        source = pick((f"{who} says {body}", f"{who} said that {body}", f"according to {who}, {body}",
                       f"{who} told me {body}", f"i heard that {body}", f"{body}, {who} says",
                       f"{who} thinks {body}", f"{body}, according to {who}", f"i read that {body}",
                       f"{who} claims {body}", f"{who} wrote that {body}"))
        add(start+source+end+".", "report")
        other = pick((f"what does {a} mean", f"i wrote {a} next to {b}", f"i have a {a} for {b}",
                      f"what is the difference between {a} and {b}", f"call a full {a} a {b}",
                      f"an empty {a} is a {b}", f"a {a} becomes a {b} when full",
                      f"if a {a} is full it becomes a {b}", f"i'm talking about {a} and {b}",
                      f"how many {a} fit in {b}", f"i like the word {a}", f"my name is {a}",
                      f"can you use {a} in a sentence", "how many pebs can a ziv hold",
                      "how many pebs fit in Riva's ziv", "what does a full ziv become",
                      "what is the capacity of Sion's ziv in pebs", "does that mean i can go",
                      "i love baking", "how are you", "do you like cookies", "i mean my speed"))
        add(start+other+end+pick((".", "?", "")), "other")
    return data


def prepare(data, device):
    vocab = {w: i for i, w in enumerate(sorted({w for t in data for w in t.tokens} - HIDDEN), 3)}
    samples = {}
    for t, y in data.items():
        key = encode(t, vocab)
        if samples.setdefault(key, y) != y:
            raise ValueError("Conflicting lesson labels after masking")
    rows = [(*x, y) for x, y in samples.items()]
    return vocab, [torch.tensor(a, device=device) for a in zip(*rows, strict=True)]


def fit(seed, vocab, familiar, data):
    torch.manual_seed(seed)
    ids, suffix, caps, y = data
    model = Reader(vocab, familiar).to(ids.device)
    opt = torch.optim.AdamW(model.parameters(), lr=.003)
    for epoch in range(9):
        for ix in torch.randperm(len(ids), device=ids.device).split(192):
            x = ids[ix]
            mask = torch.rand_like(x, dtype=torch.float) < (.1 if epoch < 6 else .02)
            logits, links = model(x.masked_fill((x >= 3) & mask, 1), suffix[ix], caps[ix])
            address = y[ix, 1:]
            loss = F.cross_entropy(logits, y[ix, 0])
            loss += F.cross_entropy(links, address, reduction="sum") / address.ne(-100).sum().clamp_min(1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 2.)
            opt.step()
    return model.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    start = perf_counter()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    root = DIRECTORY.parent
    hashes = json.loads((root/"report_trial.json").read_bytes())["hashes"]
    familiar = set()
    for seed in SEEDS:
        path = SCOPE/f"full-{seed}.pt"
        if hashes[path.relative_to(root).as_posix()] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError("Parent changed")
        words = set(frozen(SCOPE, "full", seed).vocab)
        if familiar and familiar != words:
            raise ValueError("Different familiar vocabularies")
        familiar = words
    data = examples()
    vocab, tensors = prepare(data, args.device)
    print(len(data), len(tensors[0]), len(vocab), len(familiar), Counter(ACTIONS[y[0]] for y in data.values()),
          flush=True)
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for seed in SEEDS:
        model = fit(seed, vocab, familiar, tensors)
        path = DIRECTORY/f"lesson-{seed}.pt"
        with path.open("xb") as out:
            torch.save(dict(version=1, seed=seed, vocab=vocab, familiar=sorted(familiar), actions=ACTIONS,
                            state=model.state_dict()), out)
        print(seed, sum(p.numel() for p in model.parameters()), round(perf_counter()-start, 2), flush=True)


if __name__ == "__main__":
    main()
