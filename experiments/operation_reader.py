"""Propose a binary operation and two mention addresses from a masked question.

Independent of numeric values. A separate executor must validate the proposal,
including zero denominators. Class order is add, subtract, multiply, divide.
For commutative operations keep only ascending address pairs. The same joint
loss scores every legal operation and order. In the position control the
embedding receives one shared ID for all non-number words and the lexical
equality features vanish.

Before the synthetic checks, expect one fit on 2,600 short CPU examples
to take under 20 seconds with one Torch thread. Expect the language reader
to separate six different labels on six equal-length cue strings despite
all numbers changing. A position reader necessarily gives one identical
answer on those six. This is a capacity check, not a generalization claim.
"""

from collections import Counter
from pathlib import Path

import torch
from torch import nn

if __package__:
    from .quantity_literals import NUM, SLOTS, WIDTH
else:
    from quantity_literals import NUM, SLOTS, WIDTH

MAX_WORDS = 2304
EPOCHS = 12
BATCH = 64
FORMAT = "masked-binary-program-v1"


def vocabulary(texts):
    counts = Counter(word for t in texts for word in t.words if word != NUM)
    words = sorted((w for w in counts if counts[w] >= 2), key=lambda w: (-counts[w], w))
    return {w: i for i, w in enumerate([NUM, *words[:MAX_WORDS]], 2)}


def _features(text, vocab, blind):
    words = text.words
    pos = text.positions
    if (len(words) > WIDTH or len(pos) != len(text.values)
            or not 2 <= len(pos) <= SLOTS):
        raise ValueError("Expected 2 to 10 masked quantities within the token limit")
    ids = [1 if blind and w != NUM else vocab.get(w, 1) for w in words]
    # Preserve lexical identity even for words absent from the fitted vocabulary.
    # Local addresses are only compared, never embedded as vocabulary features.
    counts = Counter(words)
    follows = {i+1 for i in pos if i+1 < len(words) and words[i+1] != NUM}
    next_words = {words[i] for i in follows}
    features = [
        (i / len(words), (len(words)-i)/WIDTH,
         not blind and w != NUM and counts[w] > 1, not blind and w in next_words)
        for i, w in enumerate(words)
    ]
    adjacent = [words[i+1] if i+1 in follows else None for i in pos]
    addresses = [adjacent.index(w)+1 if w and not blind else 0 for w in adjacent]
    return (ids + [0]*(WIDTH-len(ids)), features + [(0, 0, 0, 0)]*(WIDTH-len(ids)),
            list(pos) + [-1]*(SLOTS-len(pos)), addresses + [0]*(SLOTS-len(pos)))


def encode(texts, vocab, blind):
    ids, features, positions, addresses = zip(*(_features(t, vocab, blind) for t in texts))
    return (torch.tensor(ids), torch.tensor(features, dtype=torch.float32),
            torch.tensor(positions), torch.tensor(addresses))


def _label(text, program):
    op, i, j = program
    if (any(type(v) is not int for v in (op, i, j)) or op not in range(4)
            or i not in range(len(text.positions)) or j not in range(len(text.positions))
            or i == j or (op in (0, 2) and i > j)):
        raise ValueError("Invalid or noncanonical operation label")
    return (op*SLOTS + i)*SLOTS + j


class Reader(nn.Module):
    def __init__(self, vocab, seed, *, blind=False):
        super().__init__()
        self.vocab, self.seed, self.blind = vocab, seed, blind
        self.embedding = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.local = nn.Conv1d(20, 32, 5, padding=2)
        self.context = nn.Conv1d(32, 32, 5, dilation=2, padding=4)
        self.dropout = nn.Dropout(.1)
        self.left = nn.Linear(32, 32)
        self.right = nn.Linear(32, 32)
        self.summary = nn.Linear(32, 32)
        self.pair = nn.Linear(2, 32)
        self.head = nn.Linear(32, 4)

    def forward(self, ids, features, pos, addresses):
        # Mask padding between convolutions so padding cannot contribute evidence.
        padding = (ids == 0).unsqueeze(1)
        x = torch.cat((self.dropout(self.embedding(ids)), features), dim=-1)
        local = self.local(x.transpose(1, 2)).relu().masked_fill(padding, 0)
        hidden = self.dropout((local + self.context(local)).relu())
        pooled = hidden.masked_fill(padding, -torch.inf).amax(-1)
        mentions = hidden.gather(2, pos.clamp(min=0).unsqueeze(1).expand(-1, 32, -1)).transpose(1, 2)
        a, b = addresses.unsqueeze(2), addresses.unsqueeze(1)
        before = pos.unsqueeze(2) < pos.unsqueeze(1)
        pair = torch.stack((before, (a == b) & (a != 0)), dim=-1).float()
        h = (self.left(mentions).unsqueeze(2) + self.right(mentions).unsqueeze(1)
             + self.summary(pooled)[:, None, None] + self.pair(pair))
        scores = self.head(h.relu()).permute(0, 3, 1, 2)
        different = before | before.transpose(1, 2)
        legal = torch.stack((before, different, before, different), dim=1)
        valid = pos >= 0
        legal &= (valid.unsqueeze(2) & valid.unsqueeze(1)).unsqueeze(1)
        return scores.masked_fill(~legal, -torch.inf)

    @torch.inference_mode()
    def predict_many(self, texts):
        texts = list(texts)
        result = []
        for start in range(0, len(texts), BATCH):
            scores = self(*encode(texts[start:start+BATCH], self.vocab, self.blind))
            for index in scores.flatten(1).argmax(1).tolist():
                pair, j = divmod(index, SLOTS)
                op, i = divmod(pair, SLOTS)
                result.append((op, i, j))
        return result

    def predict(self, text):
        return self.predict_many([text])[0]


def train(rows, seed, *, blind=False):
    texts, programs = zip(*rows, strict=True)
    vocab = vocabulary(texts)
    inputs = encode(texts, vocab, blind)
    labels = torch.tensor([_label(t, p) for t, p in zip(texts, programs, strict=True)])
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = Reader(vocab, seed, blind=blind)
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for idx in torch.randperm(len(texts)).split(BATCH):
                scores = model(*(t[idx] for t in inputs)).flatten(1)
                loss = nn.functional.cross_entropy(scores, labels[idx])
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
        return model.eval()


def save(model, path):
    # Preserve prior fits. Caller owns the checkpoint directory.
    with Path(path).open("xb") as out:
        torch.save(dict(format=FORMAT, vocab=model.vocab, seed=model.seed,
                        blind=model.blind, state=model.state_dict()), out)


def load(path):
    bundle = torch.load(path, map_location="cpu", weights_only=True)
    vocab = bundle["vocab"]
    if (bundle["format"] != FORMAT or type(bundle["seed"]) is not int
            or type(bundle["blind"]) is not bool or not isinstance(vocab, dict)
            or len(vocab) > MAX_WORDS+1 or vocab.get(NUM) != 2
            or any(type(w) is not str or type(i) is not int for w, i in vocab.items())
            or sorted(vocab.values()) != list(range(2, len(vocab)+2))):
        raise ValueError("Invalid operation reader checkpoint")
    with torch.random.fork_rng(devices=[]):
        model = Reader(vocab, bundle["seed"], blind=bundle["blind"])
        model.load_state_dict(bundle["state"], strict=True)
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite operation reader weights")
    return model.eval()
