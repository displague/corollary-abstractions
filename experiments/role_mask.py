"""Owner candidate restriction for the frozen deferred reader."""
from collections import Counter
from functools import lru_cache
import math

import torch

import deferred_reader as reader


def restrict(line, scores, abstain=False):
    """Exclude absent named identities at literal positions only."""
    absent = [reader.TAGS.index(slot) for slot in reader.SLOTS if line.owner(slot) is None]
    result = scores.clone()
    other = reader.TAGS.index("other")
    for literal in line.numbers:
        row = result[literal.index]
        if absent:
            if abstain:
                row[other] = torch.maximum(row[other], row[absent].max())
            row[absent] = -torch.inf
    return result


def unique_owners(line, scores):
    """Best finite joint tag assignment with at most one link per owner.

    No-link and all nonowner tags can repeat. A tied optimum has no
    unique interpretation. There is no requirement to use every owner or
    even to emit a link. The subsequent standard decoder validates tags.
    """
    bits = {reader.TAGS.index(owner): 1 << i for i, owner in enumerate(reader.OWNERS)}
    rows = [scores[n.index].tolist() for n in line.numbers]

    @lru_cache(maxsize=None)
    def best(position, occupied):
        if position == len(rows):
            return 0., ()
        winning_score, winning_tags = -math.inf, None
        for tag, value in enumerate(rows[position]):
            bit = bits.get(tag, 0)
            if not math.isfinite(value) or bit & occupied:
                continue
            tail_score, tail = best(position+1, occupied | bit)
            score = value+tail_score
            if score > winning_score:
                winning_score = score
                winning_tags = None if tail is None else (tag, *tail)
            elif score == winning_score:
                winning_tags = None
        return winning_score, winning_tags

    return best(0, 0)[1]


def decision(line, a, t, constrained=True, mode="mask"):
    """Decode one frozen forward pass; auxiliary controls share the same path."""
    if not torch.isfinite(a).all() or not torch.isfinite(t).all():
        raise ValueError("Non-finite pointer scores")
    if (a == a.max()).sum() != 1:
        return reader.SKIP
    action = reader.ACTIONS[a.argmax().item()]
    ownership = action in ("hold", "revise")
    if ownership:
        t = restrict(line, t, abstain=mode == "abstain")
    if ((t == t.amax(1, True)).sum(1) != 1).any():
        return reader.SKIP
    labels = t.argmax(-1).tolist()
    if ownership and mode == "unique":
        assignment = unique_owners(line, t)
        if assignment is None:
            return reader.SKIP
        for literal, tag in zip(line.numbers, assignment, strict=True):
            labels[literal.index] = tag
    tags = tuple(reader.TAGS[i] for i in labels)
    if constrained:
        tags = reader.constrain(line, action, t, tags)
    return reader.decode(line, action, tags) if tags else reader.SKIP


@torch.inference_mode()
def vote_mode(readers, line, constrained=True, mode="mask"):
    if mode not in ("mask", "unique", "abstain"):
        raise ValueError("Unknown owner-mask mode")
    x = torch.tensor([reader.encode(line, readers[0].vocab)])
    choices = []
    for model in readers:
        a, t = model(x)
        choices.append(decision(line, a[0], t[0, :len(line.tokens)], constrained, mode))
    choice, count = Counter(choices).most_common(1)[0]
    return choice if count*2 > len(readers) else reader.SKIP


def vote(readers, line, constrained=True):
    """Drop-in alternative to deferred_reader.vote; no evaluator dependency."""
    return vote_mode(readers, line, constrained)
