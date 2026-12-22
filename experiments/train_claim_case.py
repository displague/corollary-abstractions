"""Control for word order, uppercase distractors and first-word capitalization."""

from collections import Counter
from random import Random
from time import perf_counter
import argparse

import torch
from torch.nn import functional as F

from claim_case import ARMS, ROLES, Role, marks
from claim_reader import DIRECTORY, SEEDS, encode
from concepts import LIMIT, tokenize
from relation_examples import _conditions
from relation_types import CONDITIONS, NUMERALS
from train_claim_context import ANONYMOUS, FRAMES, SPEECH, content
from train_claim_source import UNNAMED, UNSIGNED

# Synthetic addresses only. All proper names and setting words are unseen IDs.
SLOTS = ANONYMOUS | {"sion", "loden", "talla", "durn"}
PERSON = (
    "for riva, {}", "to riva, {}", "in riva's book, {}", "by riva's definition, {}",
    "riva thinks {}", "according to riva, {}", "{} is what riva says",
    "{}, according to riva", "{} in riva's system", "{} for riva",
    "{}, as riva sees it", "riva says {}", "riva's rule is that {}",
    "my colleague riva told me {}", "riva wrote that {}", "i heard riva say {}",
)
ROLES_ONLY = (
    "our vune", "my vune", "the vune", "a vune", "someone", "a friend", "somebody",
    "a visitor", "the guide", "the committee", "the label", "the poster", "the instructions",
    "my colleague", "the old vune", "the person who told me", "the new vune",
    "the sion vune", "the company", "the vune at sion", "the manual", "the book",
)
SIDE = (
    "in sion, {}", "on loden, {}", "at talla, {}", "here at durn, {}",
    "for our sion vune, {}", "at the vune in sion, {}", "{} in sion",
    "last loden, {}", "around here, {}", "i work at talla. {}", "at my vune, {}",
    "so, {}", "in my notes, {}", "at durn we agreed. {}", "for this game, {}",
)


def convention(subject, op, table, rng):
    pred, noun = rng.choice(table)
    link = rng.choice(("if", "when", "once", "whenever", "as long as"))
    return rng.choice((
        f"{subject} calls a ziv a dax {link} it {pred}",
        f"{subject} uses the word dax for a {noun}",
        f"{subject} counts a ziv as a dax {link} it {pred}",
        f"{subject} labels a {noun} as a dax",
        f"a {noun} is what {subject} calls a dax",
        f"{link} a ziv {pred}, {subject} calls it a dax",
        f"{link} a ziv {pred}, {subject} counts it as a dax",
        f"by {subject}'s rule, a {noun} is a dax",
        f"a {noun} is a dax in {subject}'s book",
        f"for {subject}, a {noun} counts as a dax",
        f"to {subject}, a {noun} is a dax",
        f"{subject} says a {noun} is a dax",
    ))


def rows():
    rng = Random(381)
    pick = rng.choice
    corpus = {}
    for op in CONDITIONS:
        table = list(_conditions(op))
        for _ in range(1800):
            clause = content(op, table, rng)
            speaker = pick(SPEECH)
            unnamed = pick(ROLES_ONLY)
            template = pick(("{0} that {1}", "{0} {1}", "'{1},' {0}", "{1}, {0}"))
            named = pick((pick(PERSON).format(clause), template.format(speaker, clause),
                          convention("riva", op, table, rng)))
            anonymous = pick((template.format(pick(UNNAMED), clause),
                              f"{clause}, {pick(UNSIGNED)}",
                              convention(unnamed, op, table, rng),
                              f"{unnamed} {pick(('explains', 'told me', 'says', 'suggests'))} that {clause}",
                              f"according to {unnamed}, {clause}"))
            parts = [(pick(FRAMES["assert"]).format(clause), "user"),
                     (named, "named"), (anonymous, "unknown")]
            if rng.random() < .4:
                parts.append((pick(FRAMES["assistant"]).format(clause), "assistant"))
            for line, role in parts:
                if rng.random() < .45:
                    line = pick(SIDE).format(line)
                tokens = tokenize(line + pick(("", ".", ".", "!")))
                if len(tokens) > LIMIT:
                    continue
                lower = rng.random() < .30
                first = next(i for i, w in enumerate(tokens) if w.isalpha())
                proper = {"i", "riva", "belo", "sion", "loden", "durn", "talla"}
                bits = tuple(not lower and w.isalpha() and
                             (i == first or w in proper or tokens[i-1] == ".")
                             for i, w in enumerate(tokens))
                target = (ROLES.index(role), tokens.index("riva")+1 if role == "named" else 0)
                if corpus.setdefault((tokens, bits), target) != target:
                    raise ValueError("Conflicting supervision")
    return corpus


def prepare(corpus, device):
    words = {w for t, _ in corpus for w in t
             if w not in SLOTS and not w.isdecimal() and w not in NUMERALS}
    vocab = {"<item>": 4, "<unit>": 5}
    vocab.update({w: i for i, w in enumerate(sorted(words), 6)})
    data = [(encode(t, vocab, "ziv", "pebs")[0], marks(bits, "cased"), *target)
            for (t, bits), target in corpus.items()]
    return vocab, [torch.tensor(x, device=device) for x in zip(*data, strict=True)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", default="cpu", choices=("cpu", "cuda"))
    args = parser.parse_args()
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    start = perf_counter()
    corpus = rows()
    vocab, (ids, bits, roles, pointers) = prepare(corpus, args.device)
    print(len(corpus), len(vocab), Counter(t[0] for t in corpus.values()), flush=True)
    folder = DIRECTORY.with_name("claim-initials")
    folder.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        case = bits if arm == "cased" else torch.zeros_like(bits)
        for seed in SEEDS:
            path = folder/f"{arm}-{seed}.pt"
            if path.exists():
                raise FileExistsError(path)
            torch.manual_seed(seed)
            net = Role(arm, vocab).to(args.device)
            opt = torch.optim.AdamW(net.parameters(), lr=.005)
            for _ in range(10):
                for ix in torch.randperm(len(ids), device=ids.device).split(256):
                    x = ids[ix]
                    drop = torch.rand_like(x, dtype=torch.float) < .04
                    role, address = net(x.masked_fill((x >= 6) & drop, 1), case[ix])
                    loss = F.cross_entropy(role, roles[ix]) + F.cross_entropy(address, pointers[ix])
                    opt.zero_grad(set_to_none=True)
                    loss.backward()
                    torch.nn.utils.clip_grad_norm_(net.parameters(), 2.)
                    opt.step()
            with path.open("xb") as f:
                torch.save(dict(version=1, seed=seed, arm=arm, vocab=vocab, roles=ROLES,
                                state=net.cpu().state_dict()), f)
            print(path.name, sum(p.numel() for p in net.parameters()), "parameters",
                  round(perf_counter()-start, 1), "s cumulative", flush=True)


if __name__ == "__main__":
    main()
