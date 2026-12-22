"""Synthetic supervision for the limits of one proposition within a longer turn."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from concepts import LIMIT, tokenize
from focus_reader import DIRECTORY, KINDS, SEEDS, Reader, encode
from relation_types import NUMERALS
from train_introductions import ANONYMOUS, DENY, REPORT, UNSURE, generate
from train_limits import examples as earlier, observation

ASSERT = ("{}", "{}", "{}", "for our game {}", "for me, {}", "in our shop {}",
          "i say {}", "the rule here is that {}", "i've decided {}", "here {}",
          "as far as our vune goes, {}", "by definition {}", "remember that {}",
          "i want to establish that {}", "we know {}", "we agreed {}",
          "let's agree that {}", "here's our rule: {}", "i maintain that {}")
QUALIFY = {
    "report": REPORT + ("riva reports {}", "riva insists that {}", "riva wrote that {}",
                        "the guide claims {}", "riva tells me {}", "the label states {}",
                        "according to the card {}", "riva suggests {}", "i was told that {}",
                        "the book says that {}", "i read that {}", "riva notes {}"),
    "hypothetical": UNSURE + ("i'm wondering if {}", "it's unclear if {}", "we might find that {}",
                              "what if {}", "let's imagine {}", "i doubt that {}",
                              "it's only a guess that {}", "i'd guess {}", "i don't know if {}"),
    "deny": DENY + ("i disagree that {}", "we reject the claim that {}", "it is false that {}",
                    "it is not true that {}", "it is wrong to say {}", "i dispute that {}",
                    "i would never say {}", "it's incorrect that {}", "{} is false"),
}


def examples():
    rng = Random(46527)
    pick = rng.choice
    result = {}

    def add(t, kind, start, stop):
        if len(t) > LIMIT:
            return
        if t.count("7") != 1 or not start <= t.index("7") < stop:
            raise ValueError(f"Missing quantity in {t}")
        target = kind, start, stop-1
        if result.setdefault(t, target) != target:
            raise ValueError(f"Conflicting supervision for {t}")

    def combine(target, aside, kind, first, join):
        # Standalone sentences keep their punctuation. Conjunctions join two spans.
        left, right = (target, aside) if first else (aside, target)
        a = tokenize(left + ("." if join == "." else ""))
        b = tokenize(right + ".")
        mid = () if join == "." else tokenize(join)
        t = a + mid + b
        start, stop = (0, len(a)) if first else (len(a)+len(mid), len(t))
        add(t, kind, start, stop)

    for t, kind in rng.sample(list(earlier().items()), 30000):
        add(t, kind, 0, len(t))
    for _ in range(24500):
        vessel = pick(("box", "durn", "bin", "bag", "case", "tin", "tray", "jar", "rack"))
        amount = pick(("", "", "exactly ", "up to ", "at most ", "a maximum of ")) + "7 pebs"
        verb = pick(("holds", "takes", "fits", "can hold", "has space for", "has room for",
                     "has a capacity of", "can fit", "is designed for", "will hold"))
        fact = pick((f"a ziv {verb} {amount}", f"each ziv {verb} {amount}",
                     f"the capacity of a ziv is {amount}", f"a ziv is a {vessel} for {amount}",
                     f"we call a {vessel} that {verb} {amount} a ziv",
                     f"a ziv is a {vessel} that {verb} {amount}",
                     f"ziv means a {vessel} with room for {amount}",
                     f"i call a {vessel} for {amount} a ziv", f"a ziv {verb} {amount}",
                     generate(rng)))
        noun = pick(("durn", "vune", "strap", "lid", "base", "handle", "label", "top", "case",
                     "cover", "material", "tag", "design", "container", "box", "bag", "seal"))
        adj = pick(("red", "blue", "vune", "durn", "large", "wooden", "heavy", "round",
                    "small", "new", "different", "loose", "flat", "brown", "plastic", "old"))
        subject = pick(("the ", "the ", "its ", "my ", "that ")) + noun
        aside = pick((f"{subject} is {adj}", f"{subject} looks {adj}",
                      f"{subject} should be {adj}", f"{subject} is {adj}",
                      f"we use a {adj} {noun}", f"i like the {adj} {noun}",
                      "we need another vune", "it's from the shop", "there is a durn inside",
                      f"{subject} is made of vune", f"it has a {adj} {noun}"))
        positive = pick(ASSERT)
        kind = pick(tuple(QUALIFY))
        frame = pick(QUALIFY[kind])
        first = pick((False, True))
        swap = pick((False, True))
        join = pick((".", ".", ".", ".", "and", "but", ", but", ", and", ", while",
                     "while", ", although", ", yet", "even though", "though", ", whereas"))
        combine(positive.format(fact), frame.format(aside), "capacity", first, join)
        combine(frame.format(fact), positive.format(aside), kind, first != swap, join)
        if rng.random() < .35:
            combine(observation(pick), frame.format(aside), "observed", first, join)
        if rng.random() < .45:
            # Both clauses use a local qualification. Move only that marker.
            for status, a, b in (("deny", "not ", ""), ("capacity", "", "not "),
                                 ("hypothetical", "perhaps ", ""), ("capacity", "", "perhaps ")):
                combine(f"the capacity of a ziv is {a}{amount}", f"{subject} is {b}{adj}",
                        status, first, join)
    return result


def prepare(rows, device):
    vocab = {w: i for i, w in enumerate(sorted({w for t in rows for w in t
             if not w.isdecimal() and w not in NUMERALS and w not in ANONYMOUS}), 3)}
    masked = {}
    for t, target in rows.items():
        key = tuple(encode(t, vocab)[0])
        if masked.setdefault(key, target) != target:
            raise ValueError(f"Conflicting masked labels for {t}")
    x = torch.tensor(list(masked), device=device)
    y = torch.tensor([(KINDS.index(k), a, b) for k, a, b in masked.values()], device=device)
    return vocab, x, y


def fit(seed, vocab, x, y):
    torch.manual_seed(seed)
    net = Reader(vocab).to(x.device)
    opt = torch.optim.AdamW(net.parameters(), lr=.003)
    for epoch in range(8):
        for ix in torch.randperm(len(x), device=x.device).split(256):
            t = x[ix]
            p = .08 if epoch < 6 else .02
            mask = t.ge(3) & (torch.rand_like(t, dtype=torch.float) < p)
            labels, links = net(t.masked_fill(mask, 1))
            loss = F.cross_entropy(labels, y[ix, 0]) + F.cross_entropy(links, y[ix, 1:])
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
            opt.step()
    return net.cpu().eval()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    rows = examples()
    vocab, x, y = prepare(rows, args.device)
    print(len(rows), len(x), len(vocab), Counter(k for k, *_ in rows.values()), flush=True)
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for seed in SEEDS:
        path = DIRECTORY/f"focus-{seed}.pt"
        if path.exists():
            raise FileExistsError(path)
        model = fit(seed, vocab, x, y)
        with path.open("xb") as f:
            torch.save(dict(version=1, seed=seed, kinds=KINDS,
                            vocab=vocab, state=model.state_dict()), f)
        print(path.name, sum(p.numel() for p in model.parameters()), "parameters",
              round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
