"""Fit a separate small source check using generated matched contrasts only."""

import argparse
from collections import Counter
from random import Random
from time import perf_counter

import torch
from torch.nn import functional as F

from claim_reader import SEEDS, encode
from claim_source import FOLDER, Source
from concepts import LIMIT, tokenize
from relation_examples import _conditions
from relation_types import CONDITIONS, NUMERALS
from train_claim_context import ANONYMOUS, FRAMES, SPEECH, content, expanded


UNNAMED = (
    "someone told me", "somebody said", "a stranger explained", "someone mentioned",
    "one of my friends says", "my colleague told me", "my friend told me",
    "a coworker suggested", "people say", "some people think", "they told me",
    "i heard", "i hear", "i overheard", "i read", "it was said", "they say",
    "i was told", "we were told", "it has been suggested", "i was informed",
    "word is", "rumor has it", "i remember hearing", "i have heard",
    "i read somewhere", "i was once told", "i've heard", "i'm told",
    "the guide says", "the instructions mention", "a note says", "the sign said",
    "the book claims", "the manual explains", "the label says", "a poster said",
    "an old rulebook says", "the sheet suggests", "the message says",
    "a vune says", "a vune told me", "my vune said", "the vune reads",
    "a vune whispered", "the vune suggested", "a vune told us", "another vune said",
    "somebody at the vune said", "a friend mentioned", "an instructor explained",
    "a neighbor thinks", "he said", "she said", "the author says",
    "a person here claimed", "it is said", "i've been told",
)
UNSIGNED = (
    "according to the vune", "according to a friend", "according to my notes",
    "according to the manual", "in the book", "on the label", "from what i hear",
    "as i was told", "or so i'm told", "or so they say", "according to someone",
    "according to them", "according to an old vune", "according to the sign",
)


def rows():
    rng = Random(370)
    pick = rng.choice
    corpus = {}

    def add(text, anonymous):
        t = tokenize(text)
        if len(t) <= LIMIT and corpus.setdefault(t, anonymous) != anonymous:
            raise ValueError("Conflicting source labels")

    # Replay all types of valid use. The base grammar also includes unnamed
    # examples under 'other', which are deliberately excluded from this sample.
    base = [t for t, kind, *_ in expanded(False) if kind != "other"]
    for t in rng.sample(base, 22000):
        corpus[t] = False
    for op in CONDITIONS:
        choices = list(_conditions(op))
        for _ in range(1750):
            clause = content(op, choices, rng)
            unnamed = pick(UNNAMED)
            named = pick((*SPEECH, "riva said", "riva told me", "riva mentioned",
                          "my friend riva said", "my colleague riva explained",
                          "i heard riva say", "i heard from riva", "riva thinks",
                          "riva says", "you said", "you told me", "you explained"))
            quote = pick(("'", '"', ""))
            template = pick(("{0} that {1}", "{0} {1}", "{0}, "+quote+"{1}"+quote,
                             quote+"{1},"+quote+" {0}", "{0}: "+quote+"{1}"+quote))
            stop = pick(("", ".", "."))
            add(template.format(unnamed, clause)+stop, True)
            add(template.format(named, clause)+stop, False)
            if rng.random() < .45:
                suffix = pick((False, True))
                for prefix, anon in ((pick(UNSIGNED), True),
                                     (pick(("according to riva", "according to you",
                                            "as riva told me", "as you said")), False)):
                    add((f"{clause}, {prefix}" if suffix else f"{prefix}, {clause}")+stop, anon)
            if rng.random() < .5:
                add(pick(FRAMES["assert"]).format(clause)+stop, False)
    return corpus


def prepare(corpus, device):
    words = {w for t in corpus for w in t
             if not w.isdecimal() and w not in ANONYMOUS and w not in NUMERALS}
    vocab = {"<item>": 4, "<unit>": 5}
    vocab.update({w: i for i, w in enumerate(sorted(words), 6)})
    features = {}
    for t, label in corpus.items():
        ids = tuple(encode(t, vocab, "ziv", "pebs")[0])
        if features.setdefault(ids, label) != label:
            raise ValueError(f"Conflicting masked label {t}")
    return (vocab, torch.tensor(list(features), device=device),
            torch.tensor(list(features.values()), dtype=torch.float, device=device))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda"))
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    corpus = rows()
    vocab, ids, labels = prepare(corpus, args.device)
    print(len(corpus), Counter(corpus.values()), len(vocab), len(ids), flush=True)
    FOLDER.mkdir(parents=True, exist_ok=True)
    for seed in SEEDS:
        path = FOLDER/f"source-{seed}.pt"
        if path.exists():
            raise FileExistsError(path)
        torch.manual_seed(seed)
        net = Source(vocab).to(args.device)
        opt = torch.optim.AdamW(net.parameters(), lr=.005)
        for _ in range(10):
            for ix in torch.randperm(len(ids), device=ids.device).split(256):
                x = ids[ix]
                drop = torch.rand_like(x, dtype=torch.float) < .04
                logits = net(x.masked_fill((x >= 6) & drop, 1))
                loss = F.binary_cross_entropy_with_logits(logits, labels[ix])
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
                opt.step()
        with path.open("xb") as f:
            torch.save(dict(version=1, seed=seed, vocab=vocab, state=net.cpu().state_dict()), f)
        print(path.name, sum(p.numel() for p in net.parameters()), "parameters",
              round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
