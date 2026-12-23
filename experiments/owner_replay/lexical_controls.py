"""Capacity controls and explicitly privileged probes for the opened quartets."""
from collections import Counter
from copy import copy
from random import Random

import torch

from experiments.owner_choice import learn
from . import lexical, verbs_sessions


def bag(tokens, vocab):
    ids, flags = learn.encode(tokens, vocab, "words")
    return tuple(sorted((i, *pair) for i, pair in zip(ids, flags, strict=True) if i != learn.PAD))


def vector(x):
    row = [0.] * (158 * 4)
    for i, capital, plural in x:
        row[i*4 + capital*2 + plural] += 1
    return row


def train_bag(vocab, seed, examples):
    """Ridge with unit penalty on one rendering of all selected training lessons."""
    rng = Random(seed)
    x, y = [], []
    for r in examples:
        tokens, _ = lexical.fit.speech.render(r, rng, pointers=True)
        x.append(vector(bag(tokens, vocab)))
        y.append(1. if r.act == 0 else -1.)
    a = torch.tensor(x, dtype=torch.float64)
    target = torch.tensor(y, dtype=a.dtype)
    return torch.linalg.solve(a.T @ a + torch.eye(a.shape[1], dtype=a.dtype), a.T @ target)


def separable(features, labels):
    yes, = [x for x, y in zip(features, labels, strict=True) if y]
    return features.count(yes) == 1


def inputs(groups, labels, vocab, rows):
    """Count admissible ceilings. A distinguishable input need not be learned."""
    counts = Counter()
    for lines, truth, row in zip(groups, labels, rows, strict=True):
        counts.update(dict(token_length=separable([len(t) for t in lines], truth),
                           characters=separable([len(s) for s in row["statements"]], truth),
                           bag=separable([bag(t, vocab) for t in lines], truth),
                           ordered=separable([learn.encode(t, vocab, "words") for t in lines], truth)))
    return dict(counts)


def unordered(factory, rows, *, arm=lexical.SELECTED, examples=None):
    """Run the same ridge decision in isolation and in a separate Chat replay."""
    from dialogue import Chat
    vocab = factory.panels[arm].vocab
    if examples is None:
        examples = lexical.fit.examples(lexical.SELECTED)
    weights = torch.stack([train_bag(vocab, seed, examples) for seed in learn.SEEDS])

    def choose(tokens):
        x = torch.tensor(vector(bag(tokens, vocab)), dtype=weights.dtype)
        return int((weights @ x > 0).sum()) >= 2

    c = factory()
    c.reader.condition = choose
    chat = Chat(candidate=c)
    verbs_sessions.old.prepare(chat)
    predictions, sessions, traces = [], [], []
    for r in rows:
        predictions.append([choose(learn.tokenize(s)) for s in r["statements"]])
        for s in r["statements"]:
            replies, trace = verbs_sessions.trace(chat, (s, r["question"]))
            sessions.append(dict(replies=replies))
            traces.append(trace)
    return predictions, sessions, traces


def given_sign(factory, tokens, branch):
    """Reveal judgment position and direction. Retain the actual speaker problem."""
    probe = copy(factory.panel.reference)
    probe.vocab = copy(probe.vocab)
    verb = branch["verb"]
    if [w.lower() for w in tokens].count(verb) != 1:
        raise ValueError("Ambiguous diagnostic address")
    probe.vocab[verb] = probe.vocab[lexical.fit.SIGNS[branch["positive"]]]
    return probe(tokens).act == "open"


def given_act(factory, rows, truth):
    """Keep all preconditions and address checks, supplying only the isolated vote."""
    from dialogue import Chat
    c = factory()
    chat = Chat(candidate=c)
    verbs_sessions.old.prepare(chat)
    sessions, histories = [], []
    for r, labels in zip(rows, truth, strict=True):
        for line, allowed in zip(r["statements"], labels, strict=True):
            c.reader.condition = lambda tokens, vote=allowed: vote
            turns, events = verbs_sessions.trace(chat, (line, r["question"]))
            sessions.append(dict(replies=turns))
            histories.append(events)
    return sessions, histories
