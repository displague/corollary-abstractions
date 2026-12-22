"""Matched synthetic scope examples. Only the training generator sees these constructions."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from concepts import LIMIT, tokenize
from definition_examples import examples as earlier
from limit_reader import ARMS, DIRECTORY, KINDS, SEEDS, Reader, encode
from relation_types import NUMERALS
from train_introductions import (ANONYMOUS, ASK, DENY, PLACES, REPORT, UNSURE, generate)


def observation(pick):
    place = pick(("in", "inside", "inside of", "within"))
    item = pick(("the ziv", "this ziv", "a ziv", "my ziv", "our ziv", "that ziv"))
    when = pick(("today", "now", "so far", "at present", "right now", "currently",
                 "at the moment", "this morning", "already", "at this point"))
    discover = pick(("there are", "there were", "i see", "i noticed", "i saw", "i counted",
                     "we've got", "i found", "i can see", "we have", "i've got", "we spotted"))
    event = pick(("holds", "contains", "has", "is carrying", "is holding", "is storing"))
    return pick((
        f"{discover} 7 pebs {place} {item}", f"{place} {item} {discover} 7 pebs",
        f"{item} {event} 7 pebs {when}", f"{when} {item} {event} 7 pebs",
        f"{item} {when} {event} 7 pebs", f"{when} {discover} 7 pebs {place} {item}",
        f"{item} {event} 7 pebs {place} it", f"{item} is packed with 7 pebs",
        f"7 pebs are {place} {item}", f"7 pebs sit {place} {item} {when}",
        f"i put 7 pebs {place} {item}", f"i filled {item} with 7 pebs",
        f"we packed 7 pebs into {item}", f"7 pebs went into {item}",
        f"{item} contained 7 pebs", f"we left 7 pebs {place} {item}",
        f"i opened {item} and found 7 pebs", f"{item} has 7 pebs in it {when}",
        f"i checked {item}. {discover} 7 pebs", f"i loaded {item} with 7 pebs",
        f"the contents of {item} are 7 pebs", f"{item} had 7 pebs in it",
    ))


def examples():
    rng = Random(4259)
    pick = rng.choice
    rows = {}

    def add(tokens, kind):
        if len(tokens) <= LIMIT and rows.setdefault(tokens, kind) != kind:
            raise ValueError(f"Conflicting scope supervision {tokens}")

    for t, action, _ in earlier():
        if action == "define":
            add(t, "capacity")
    for _ in range(16000):
        lead = pick(PLACES)
        fact = generate(rng)
        obj = pick(("box", "tray", "durn", "bag", "holder", "basket", "case", "jar"))
        desc = pick(("for", "with space for", "that holds", "that will fit",
                     "with a capacity of", "that takes", "with room for"))
        noun = f"a {obj} {desc} 7 pebs"
        source = pick(("riva", "sion", "my friend", "riva from work", "our guide",
                       "the manual", "the vune", "the vune guide", "our catalog", "the book",
                       "the old note", "a sign", "the document", "the card", "the poster",
                       "the instructions", "my teacher", "the label", "a letter from riva"))
        verb = pick(("says", "said", "reads", "claims", "states", "suggests",
                     "notes", "explains", "insists", "reports", "mentions", "tells me"))
        naming = pick(("describes", "defines", "lists", "identifies", "refers to"))
        speech = pick(("according to", "as stated by", "in the words of", "as per"))
        reference = pick((
            f"{source} {verb} {{}}", f"{source} {verb} that {{}}",
            f"{speech} {source}, {{}}", f"{{}}, {speech} {source}",
            f"{{}}, {source} {verb}", f"'{{}}' {source} {verb}",
            f"{source} calls {noun} a ziv", f"{source} {naming} a ziv as {noun}",
            f"{source} {naming} {noun} as a ziv", f"{source} gives a ziv a capacity of 7 pebs",
            f"{source} uses ziv to mean {noun}", f"i read in {source} that {{}}",
            f"{{}} is what {source} {verb}", pick(REPORT),
        ))
        denial = pick((
            pick(DENY), pick(DENY), f"a ziv isn't {noun}", f"i don't call {noun} a ziv",
            f"a ziv does not mean {noun}", f"we never call {noun} a ziv",
            f"calling {noun} a ziv is {pick(('wrong', 'incorrect', 'a mistake', 'false'))}",
            f"it's incorrect to call {noun} a ziv", f"don't call {noun} a ziv",
            "it's false that {}", "it's wrong that {}", "{}, that's wrong",
            "it is untrue that {}", "that is false: {}", "i disagree that {}",
            "a ziv doesn't hold 7 pebs", "a ziv can't take 7 pebs",
            "a ziv has no capacity of 7 pebs", "it is a mistake to say {}",
        ))
        possible = pick((
            pick(UNSURE), pick(ASK), "imagine {}", "let's suppose {}", "if {}",
            "what if {}", "assuming {}", "if {} what would happen?",
            "it's possible {}", "{}, i guess", "{}, maybe", "i doubt that {}",
            f"a ziv might be {noun}", f"let's pretend a ziv means {noun}",
            f"a ziv could be {noun}", "could a ziv hold 7 pebs?", "a ziv may hold 7 pebs",
            f"would you call {noun} a ziv?", f"would a ziv be {noun}?",
            "a ziv probably has a capacity of 7 pebs", "perhaps a ziv holds 7 pebs",
        ))
        for kind, claim in zip(KINDS, (fact, observation(pick), reference.format(fact),
                                       possible.format(fact), denial.format(fact)), strict=True):
            end = "" if claim.endswith("?") else pick(("", ".", ".", "!"))
            add(tokenize(lead+claim+end), kind)
    return rows


def prepare(rows, device):
    vocab = {w: i for i, w in enumerate(sorted({w for t in rows for w in t
             if not w.isdecimal() and w not in NUMERALS and w not in ANONYMOUS}), 3)}
    encoded = {}
    for t, kind in rows.items():
        key = tuple(encode(t, vocab)[0])
        if encoded.setdefault(key, kind) != kind:
            raise ValueError(f"Conflicting anonymous examples {t}")
    return (vocab, torch.tensor(list(encoded), device=device),
            torch.tensor([KINDS.index(y) for y in encoded.values()], device=device))


def fit(arm, seed, vocab, ids, labels):
    torch.manual_seed(seed)
    net = Reader(vocab, arm).to(ids.device)
    opt = torch.optim.AdamW(net.parameters(), lr=.004)
    for epoch in range(8):
        for ix in torch.randperm(len(labels), device=ids.device).split(256):
            x = ids[ix]
            p = .08 if epoch < 6 else .02
            mask = (x >= 3) & (torch.rand_like(x, dtype=torch.float) < p)
            loss = F.cross_entropy(net(x.masked_fill(mask, 1)), labels[ix])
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
    vocab, ids, labels = prepare(rows, args.device)
    print(len(rows), len(ids), len(vocab), Counter(rows.values()), flush=True)
    DIRECTORY.mkdir(exist_ok=True, parents=True)
    for arm in ARMS:
        for seed in SEEDS:
            path = DIRECTORY/f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            net = fit(arm, seed, vocab, ids, labels)
            with path.open("xb") as f:
                torch.save(dict(version=1, kinds=KINDS, seed=seed, arm=arm, vocab=vocab,
                                state=net.state_dict()), f)
            print(path.name, sum(p.numel() for p in net.parameters()), "parameters",
                  round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
