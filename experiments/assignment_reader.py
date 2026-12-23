"""Learn to attach a quantity to an actual participant, with an explicit no-link option."""
from collections import Counter

import torch
from torch import nn

import deferred_reader as dr
import role_mask


def features(line):
    """Two candidate identities per literal. No raw name, unit or literal enters the network."""
    if len(line.names) != 2 or len(line.numbers) != 2:
        return ()
    options = []
    for number in line.numbers:
        for focus in dr.SLOTS[:2]:
            row = []
            for i, (word, token) in enumerate(zip(line.words, line.tokens, strict=True)):
                if token in dr.SLOTS:
                    row.append("<who>" if token == focus else "<peer>")
                elif token == "<num>":
                    row.append("<value>" if i == number.index else "<other>")
                elif token == "<bound>":
                    row.append(token)
                else:
                    row.append(word)
            options.append(tuple(row))
    return tuple(options)


def encode(options, vocab):
    return [[vocab.get(w, 1) for w in row]+[0]*(dr.WIDTH-len(row)) for row in options]


class Scorer(nn.Module):
    """Shared across candidate positions. A zero logit represents no asserted link."""
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.embed = nn.Embedding(len(vocab)+2, 20, padding_idx=0)
        self.read = nn.GRU(20, 16, batch_first=True, bidirectional=True)
        self.rank = nn.Sequential(nn.Linear(96, 24), nn.Tanh(), nn.Linear(24, 1))

    def forward(self, x):
        rows = x.flatten(0, 1)
        h, _ = self.read(self.embed(rows))
        def at(word):
            return (h * rows.eq(self.vocab[word]).unsqueeze(2)).sum(1)
        pooled = h.masked_fill(rows.eq(0).unsqueeze(2), -torch.inf).amax(1)
        scores = self.rank(torch.cat((at("<who>"), at("<value>"), pooled), 1)).reshape(len(x), 2, 2)
        return torch.cat((scores, torch.zeros_like(scores[:, :, :1])), 2)


def decision(line, scores):
    if scores.shape != (2, 3) or not torch.isfinite(scores).all():
        raise ValueError("Invalid owner scores")
    if ((scores == scores.amax(1, True)).sum(1) != 1).any():
        return dr.SKIP
    ids = scores.argmax(1).tolist()
    if 2 in ids or ids[0] == ids[1]:
        return dr.SKIP
    links = tuple((n, "name:"+line.names[i]) for n, i in zip(line.numbers, ids, strict=True))
    return dr.Decision("hold", links)


def majority(votes):
    choice, n = Counter(votes).most_common(1)[0]
    return choice if n*2 > len(votes) else dr.SKIP


class Panel:
    def __init__(self, scorers):
        self.scorers = scorers

    @torch.inference_mode()
    def __call__(self, readers, line, constrained=True):
        options = features(line)
        if not options:
            return role_mask.vote(readers, line, constrained)
        # Keep the frozen per-seed action. A refused hold still cannot write.
        x = torch.tensor([dr.encode(line, readers[0].vocab)])
        pairs = torch.tensor([encode(options, self.scorers[0].vocab)])
        choices = []
        for reader, scorer in zip(readers, self.scorers, strict=True):
            actions, tags = reader(x)
            a, t = actions[0], tags[0, :len(line.tokens)]
            base = role_mask.decision(line, a, t, constrained)
            if (a == a.max()).sum() == 1 and dr.ACTIONS[a.argmax().item()] == "hold":
                base = decision(line, scorer(pairs)[0])
            choices.append(base)
        return majority(choices)
