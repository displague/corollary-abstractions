"""Balanced report generation and auxiliary verb supervision for ADR 0079."""
import argparse
from collections import Counter
from dataclasses import replace
from random import Random
from time import perf_counter

import torch

from amount_attention import view
from owned import request
from participant_reader import LIMIT, MISSING, ROOT, SEEDS, lexicon
from qualifier_examples import PEOPLE, UNITS
import train_participants as previous
import verb_alignment as readers


def context(rng, passive):
    detail = rng.choice(("the claim", "the report", "the statement", "the message",
                         "the figure", "the remark", "the detail", "the news", "this"))
    opening = rng.choice(("", "Yesterday ", "In town ", "At work ", "At the meeting ",
                          "Outside ", "After lunch ", "This morning ", "At the desk, "))
    if passive:
        form = rng.choice(("was", "has been", "was first"))
        join = rng.choice(("and", "and then", "and later", "and also"))
        return f"{opening}{detail} {form} {{x}} by {{a}} {join} {{y}} by {{b}}."
    link = rng.choice(("and", "as", "while", "and then", "before", "but"))
    ending = rng.choice(("it", "the same thing", "this", "the message", "it later"))
    if rng.choice((True, False)):
        return f"{opening}{{a}} {{x}} {detail} {link} {{b}} {{y}} {ending}."
    join = rng.choice(("that", ", which"))
    return f"{opening}{{a}} {{x}} {detail} {join} {{b}} {{y}}."


def examples(domains, n=3200):
    rng = Random(79001)
    weights = [0]*len(MISSING)
    verbs, data = set(), []
    stream = iter(previous.rows(n))
    for _ in range(n):
        group = [next(stream) for _ in range(8)]
        for i in (0, 2):
            (left, roles), (right, _) = group[i:i+2]
            x, y = [w for w, other in zip(left.tokens, right.tokens, strict=True) if w != other]
            verbs.update((x, y))
            for word, sign in ((x, 1), (y, -1)):
                for j, flag in enumerate(domains.get(word, MISSING)):
                    weights[j] += sign*flag
            a, b = (left.tokens[p] for p in roles[-2:])
            fact, offset = view(left, "local")
            frame = context(rng, i == 0)

            def combine(source, recipient, hedge=""):
                line = frame.format(a=a.capitalize(), b=b.capitalize(), x=source, y=recipient)
                line = hedge + line
                clause = request(line[0].upper()+line[1:])
                if not clause or clause.quantities:
                    raise ValueError("Invalid generated report")
                first, second = (clause, fact) if offset else (fact, clause)
                delta = (len(clause.tokens) if offset else 0)-offset
                positions = tuple(p+delta for p in roles[:4])
                turn = replace(fact, tokens=first.tokens+second.tokens,
                               capitals=first.capitals+second.capitals,
                               quantities=((positions[2], left.quantities[0][1]),))
                if len(turn.tokens) > LIMIT or any(turn.tokens.count(w) != 1 for w in (a, b, x, y)):
                    raise ValueError("Ambiguous training addresses")
                # Gold alignment exists only in the generator.
                labels = positions + tuple(turn.tokens.index(w) for w in (a, b, source, recipient))
                return turn, labels, source == x

            data.append(combine(x, y))
            data.append(combine(y, x))
            hedge = rng.choice(("Perhaps ", "I doubt that ", "It's false that ",
                                "I'm unsure if ", "It is not true that ", "I deny that "))
            denied, _, _ = combine(*rng.choice(((x, y), (y, x))), hedge)
            data.append((denied, (-1,)*8, False))
        for turn, _ in rng.sample(group[4:], 2):
            data.append((turn, (-1,)*8, False))
    counts = Counter(w for turn, _, _ in data for w in turn.tokens)
    excluded = verbs | {p.casefold() for p in PEOPLE} | set(UNITS)
    words = sorted(w for w, c in counts.items() if c >= max(8, n//20)
                   and w not in excluded and not w.isdecimal())
    return data, dict(zip(words, range(3, len(words)+3))), weights


def labels(data, arm):
    if arm not in readers.ARMS:
        raise ValueError("Unknown supervision")
    for turn, positions, first in data:
        if arm == "direct":
            a, b = positions[4:6]
            positions = positions[:4] + ((a, b) if first else (b, a))
        yield turn, positions


def train(device):
    start = perf_counter()
    domains = lexicon.load()
    data, vocab, weights = examples(domains)
    for arm in readers.ARMS:
        x, y, audit = previous.arrays(list(labels(data, arm)), vocab, domains)
        if audit["conflicts"]:
            raise ValueError("Conflicting training examples")
        print(arm, audit, len(vocab), flush=True)
        x, y = (torch.tensor(z, device=device, dtype=torch.long) for z in (x, y))
        for seed in SEEDS:
            path = readers.path(ROOT, arm, seed)
            if path.exists():
                raise FileExistsError(path)
            net = previous.fit(x, y, vocab, domains, seed, device, build=readers.constructor(arm, weights))
            path.parent.mkdir(parents=True, exist_ok=True)
            meta = readers.metadata(arm, seed, audit["digest"], weights)
            with path.open("xb") as f:
                torch.save(dict(state=net.state_dict(), vocab=vocab, meta=meta), f)
            model = readers.load(ROOT, arm, seed, domains, audit["digest"], weights)
            if (model.vocab != vocab or any(not torch.equal(p, model.state_dict()[k])
                                            for k, p in net.state_dict().items())):
                raise ValueError("Changed weights after saving")
            print(arm, seed, sum(p.numel() for p in net.parameters()), round(perf_counter()-start, 2),
                  flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    train(parser.parse_args().device)
