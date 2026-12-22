"""ADR 0077. Exchange a subset of training rows for three-person examples."""
from dataclasses import replace
from collections import Counter, defaultdict
from random import Random

from concepts import LIMIT
from owned import request
from qualifier_examples import PEOPLE

import linked_claims as linked


def frames(source, listener, reference, source_first, rng):
    # Neither the order nor the presence of three people implies a report.
    a, b = (source, listener) if source_first else (listener, source)
    direct = rng.choice((
        f"I confirmed {reference} for {a} and {b}",
        f"I verified {reference} with both {a} and {b}",
        f"I know {reference} is true and told {a} and {b}",
        f"I checked {reference} myself for {a} and {b}"))
    if source_first:
        report = rng.choice((
            f"{a} told {b} {reference}", f"{a} explained {reference} to {b}",
            f"{a} reported {reference} to {b}", f"{a} informed {b} of {reference}",
            f"{a} said {reference} to {b}", f"{a} mentioned {reference} to {b}"))
    else:
        report = rng.choice((
            f"{a} heard {reference} from {b}", f"{a} was told {reference} by {b}",
            f"{a} received {reference} from {b}", f"{a} learned {reference} from {b}",
            f"{a} was informed of {reference} by {b}", f"{a} got {reference} from {b}"))
    return direct, report


def rows(n):
    rng = Random(77001)
    stream = iter(linked.rows(n))
    for i in range(n):
        group = [next(stream) for _ in range(12)]
        if i % 8 < 2:
            turn, _, roles = group[7]
            fact, offset = linked.reader.view(turn, "local")
            source = turn.tokens[roles[-1]]
            listener = rng.choice([p for p in PEOPLE if p.casefold() not in fact.tokens
                                   and p.casefold() != source])
            ref = rng.choice(("this", "this fact", "this claim", "this statement",
                              "the following" if offset else "that"))
            pair = frames(source.capitalize(), listener, ref, (i//8) % 2 == 0, rng)
            for slot, text in enumerate(pair, 6):
                clause = request(text+".")
                if not clause or clause.quantities:
                    raise ValueError("Invalid context")
                a, b = (clause, fact) if offset else (fact, clause)
                start = len(clause.tokens) if offset else 0
                context = replace(fact, tokens=a.tokens+b.tokens, capitals=a.capitals+b.capitals,
                                  quantities=((roles[2]-offset+start, turn.quantities[0][1]),))
                positions = tuple(p-offset+start for p in roles[:-1])
                if (len(context.tokens) > LIMIT or context.tokens.count(source) != 1
                        or context.tokens.count(listener.casefold()) != 1):
                    raise ValueError("Ambiguous direction")
                speaker = context.tokens.index(source) if slot == 7 else -1
                group[slot] = context, group[slot][1], (*positions, speaker)
        yield from group


def neighbor_counts(n=4800):
    """Privileged diagnostic only. The test supplies the two candidate names."""
    counts = defaultdict(Counter)
    names = {p.casefold() for p in PEOPLE}
    for i, (turn, _, positions) in enumerate(rows(n)):
        if i % 12 != 7 or (i//12) % 8 >= 2:
            continue
        a, b = [j for j, t in enumerate(turn.tokens) if t in names and j != positions[3]]
        counts[turn.tokens[b-1]]["second" if b == positions[-1] else "first"] += 1
    return {k: dict(v) for k, v in counts.items()}


if __name__ == "__main__":
    import argparse
    import torch

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    torch.set_num_threads(2)
    torch.backends.cudnn.deterministic = True
    linked.train(parser.parse_args().device, version=linked.DIRECTION, source=rows)
