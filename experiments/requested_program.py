"""ADR 0091. Predict an operation and two literal addresses, without seeing values."""
from collections import Counter
from pathlib import Path
import re

import torch
from torch import nn

from operation_reader import vocabulary, _label
from quantity_literals import NUM, SLOTS, WIDTH, parse

FORMAT = "requested-program-v1"
SEEDS = (11, 23, 47)
ARMS = ("words", "context", "shape", "corpus")
BATCH = 64
EPOCHS = 12
F = 8


def boundary(raw):
    """Use the same unlabelled last sentence boundary on every input."""
    starts = list(re.finditer(r"[.!?]\s+(?=\S)", raw))
    return len(re.findall(r"\d+|[^\W\d_]+", raw[:starts[-1].end()].casefold())) if starts else 0


def prepare(raw):
    text = parse(raw)
    if not text or not 2 <= len(text.values) <= SLOTS:
        return None
    start = boundary(raw)
    return (text, start) if start < len(text.words) else None


def encode_one(sample, vocab, arm):
    text, start = sample
    n = len(text.words)
    if arm not in ARMS or not 0 <= start < n <= WIDTH:
        raise ValueError("Invalid arm or boundary")
    # Keep numeric addresses and the boundary in all three conditions.
    words = tuple(w if w == NUM or (arm != "shape" and (arm != "context" or i < start)) else None
                  for i, w in enumerate(text.words))
    ids = [vocab.get(w, 1) for w in words]
    counts = Counter(words)
    pos = text.positions
    prev = set(words[:start])
    query = set(words[start:])
    after = {words[p+1] for p in pos if p+1 < n}
    features = []
    for i, word in enumerate(words):
        lexical = word not in (NUM, None)
        features.append((i/n, (n-i)/WIDTH, i >= start, word == NUM,
                         lexical and counts[word] > 1, lexical and word in after,
                         lexical and word in prev and word in query,
                         lexical and word in query and counts[word] == 2))
    # Addresses encode co-reference only, including repeated unseen words.
    def address(i):
        return words.index(words[i])+1 if 0 <= i < n and words[i] not in (NUM, None) else 0

    links = [(address(p-1), address(p+1)) for p in pos]
    return (ids+[0]*(WIDTH-n), features+[(0.,)*F]*(WIDTH-n), list(pos)+[-1]*(SLOTS-len(pos)),
            links+[(0, 0)]*(SLOTS-len(pos)))


def encode(samples, vocab, arm):
    return tuple(torch.tensor(x) for x in zip(*(encode_one(r, vocab, arm) for r in samples)))


class Reader(nn.Module):
    def __init__(self, vocab, arm, seed):
        super().__init__()
        self.vocab, self.arm, self.seed = vocab, arm, seed
        self.embed = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.drop = nn.Dropout(.12)
        self.local = nn.Conv1d(16+F, 32, 5, padding=2)
        self.context = nn.Conv1d(32, 32, 5, padding=4, dilation=2)
        self.question = nn.Linear(64, 40)
        self.left = nn.Linear(32, 40)
        self.right = nn.Linear(32, 40)
        self.relations = nn.Linear(5, 40)
        self.head = nn.Linear(40, 4)

    def forward(self, ids, features, pos, links):
        # Trim only trailing masked cells in this convolutional network.
        length = int(ids.ne(0).sum(1).max())
        ids, features = ids[:, :length], features[:, :length]
        pad = ids.eq(0).unsqueeze(1)
        x = torch.cat([self.drop(self.embed(ids)), features], dim=-1)
        h = self.local(x.transpose(1, 2)).relu().masked_fill(pad, 0)
        h = self.drop((h+self.context(h)).relu()).masked_fill(pad, 0)
        question = features[:, :, 2].bool().unsqueeze(1)
        conditioned = self.question(torch.cat((h.masked_fill(question, 0).amax(-1),
                                               h.masked_fill(question.logical_not(), 0).amax(-1)), -1))
        points = h.gather(2, pos.clamp_min(0)[:, None, :].expand(-1, 32, -1)).transpose(1, 2)
        before = pos[:, :, None] < pos[:, None, :]
        a, b = links[:, :, None, :, None], links[:, None, :, None, :]
        same = ((a == b) & (a != 0)).flatten(3)
        pair = self.relations(torch.cat((before.unsqueeze(-1), same), -1).float())
        state = (conditioned[:, None, None] + self.left(points)[:, :, None]
                 + self.right(points)[:, None, :] + pair)
        scores = self.head(state.relu()).permute(0, 3, 1, 2)
        distinct = before | before.transpose(1, 2)
        valid = pos >= 0
        mask = torch.stack((before, distinct, before, distinct), 1)
        mask &= (valid[:, :, None] & valid[:, None, :])[:, None]
        return scores.masked_fill(mask.logical_not(), -torch.inf)

    @torch.inference_mode()
    def predict_many(self, samples):
        for start in range(0, len(samples), BATCH):
            scores = self(*encode(samples[start:start+BATCH], self.vocab, self.arm))
            for index in scores.flatten(1).argmax(1).tolist():
                op, pair = divmod(index, SLOTS*SLOTS)
                yield op, *divmod(pair, SLOTS)

    def predict(self, sample):
        return next(self.predict_many([sample]))


def train(rows, arm, seed):
    samples = [prepare(raw) for raw, _ in rows]
    if any(t is None for t in samples):
        raise ValueError("Unsupported training row")
    vocab = vocabulary([t for t, _ in samples])
    inputs = encode(samples, vocab, arm)
    labels = torch.tensor([_label(t, p) for (t, _), (_, p) in zip(samples, rows, strict=True)])
    with torch.random.fork_rng(devices=[]):
        torch.random.default_generator.manual_seed(seed)
        model = Reader(vocab, arm, seed)
        optimizer = torch.optim.AdamW(model.parameters(), lr=.004)
        for _ in range(EPOCHS):
            for idx in torch.randperm(len(rows)).split(BATCH):
                scores = model(*(x[idx] for x in inputs)).flatten(1)
                loss = nn.functional.cross_entropy(scores, labels[idx])
                optimizer.zero_grad(set_to_none=True)
                loss.backward()
                optimizer.step()
        return model.eval()


def save(model, path):
    with Path(path).open("xb") as stream:
        torch.save(dict(format=FORMAT, arm=model.arm, seed=model.seed, vocab=model.vocab,
                        state=model.state_dict()), stream)


def load(path, arm, seed):
    data = torch.load(path, weights_only=True, map_location="cpu")
    vocab = data["vocab"]
    if (data["format"] != FORMAT or data["arm"] != arm or data["seed"] != seed
            or arm not in ARMS or seed not in SEEDS or vocab.get(NUM) != 2
            or len(vocab) > 2305 or any(not isinstance(w, str) or type(i) is not int for w, i in vocab.items())
            or sorted(vocab.values()) != list(range(2, len(vocab)+2))):
        raise ValueError("Unexpected checkpoint")
    with torch.random.fork_rng(devices=[]):
        model = Reader(vocab, arm, seed)
        model.load_state_dict(data["state"])
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite parameter")
    return model.eval()
