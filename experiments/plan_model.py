"""Joint scores for complete proposed operations over literal addresses."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations

import torch
from torch import nn

from quantity_literals import NUM


WIDTH, SLOTS, LIMIT = 64, 4, 68
OPS = ("none", "missing", "add", "sub", "mul", "div", "ratio")
NONE = ("none", -1, -1, -1, -1)
MISSING = ("missing", -1, -1, -1, -1)


@lru_cache(maxsize=SLOTS)
def plans(n):
    """Indices are literal addresses. Symmetric factors are stored in surface order."""
    if type(n) is not int or not 2 <= n <= SLOTS:
        raise ValueError("Expected two through four quantities")
    rows = [NONE, MISSING]
    for i, j in combinations(range(n), 2):
        rows.append(("add", i, j, -1, -1))
        for target in (i, j):
            rows.append(("mul", i, j, -1, target))
            for d in range(n):
                if d not in (i, j):
                    rows.append(("ratio", i, j, d, target))
    for i, j in permutations(range(n), 2):
        for op in ("sub", "div"):
            rows.append((op, i, j, -1, -1))
    return tuple(rows)


def labels(plan, options):
    if plan[0] == "mul" and plan[-1] == -1:
        # MAWPS equations do not specify which factor carries the answer unit.
        return [p[:4] == plan[:4] for p in options]
    return [p == plan for p in options]


def pointers(plan, positions):
    op, i, j, d, target = plan
    if target != -1 and target == j:
        i, j = j, i
    return (OPS.index(op), *(0 if k == -1 else positions[k]+1 for k in (i, j, d)))


def accepts(text):
    return text is not None and 2 <= len(text.values) <= SLOTS and len(text.words) <= WIDTH


def encode(text, vocab, view="full"):
    if not accepts(text) or view not in ("full", "hidden", "unlinked"):
        raise ValueError("Invalid opening or view")
    positions = text.positions
    counts = Counter(text.words)
    units = [text.unit(i) for i in range(len(positions))]
    tail = set(text.words[positions[-1]+1:])
    links = view != "unlinked"
    ids, features = [], []
    for word in text.words:
        ids.append(1 if view == "hidden" and word != NUM else vocab.get(word, 1))
        aligned = [int(links and word == u) for u in units]
        features.append((*aligned, *([0]*(SLOTS-len(units))), int(links and counts[word] > 1),
                         int(links and word in tail), int(word == NUM), len(units)/SLOTS))
    options = plans(len(positions))
    addresses = [pointers(p, positions) for p in options]
    return (ids+[0]*(WIDTH-len(ids)), features+[(0,)*8]*(WIDTH-len(ids)),
            addresses+[(0,)*4]*(LIMIT-len(addresses)), len(addresses))


def tensors(rows):
    ids, features, proposals, sizes = zip(*rows)
    return (torch.tensor(ids), torch.tensor(features, dtype=torch.float32),
            torch.tensor(proposals), torch.tensor(sizes))


class Reader(nn.Module):
    def __init__(self, vocab):
        super().__init__()
        self.vocab = vocab
        self.embed = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.local = nn.Conv1d(24, 40, 5, padding=2)
        self.near = nn.Conv1d(40, 40, 5, padding=2)
        self.far = nn.Conv1d(40, 40, 5, padding=4, dilation=2)
        self.joint = nn.Linear(160, 40)
        self.head = nn.Linear(40, len(OPS))

    def forward(self, ids, features, proposals, sizes):
        mask = ids.ne(0).unsqueeze(1)
        x = torch.cat((self.embed(ids), features), -1).transpose(1, 2)
        h = self.local(x).relu()*mask
        h = (self.near(h)+h).relu()*mask
        h = (self.far(h)+h).relu()*mask
        pooled = h.amax(2).unsqueeze(1)
        states = torch.cat((torch.zeros_like(pooled), h.transpose(1, 2)), 1)
        op = proposals[:, :, :1]
        pos = proposals[:, :, 1:].flatten(1)
        selected = states.gather(1, pos.unsqueeze(-1).expand(-1, -1, 40))
        inputs = torch.cat((pooled.expand(-1, LIMIT, -1), selected.reshape(-1, LIMIT, 120)), -1)
        logits = self.head(self.joint(inputs).relu()).gather(2, op).squeeze(-1)
        valid = torch.arange(LIMIT, device=ids.device) < sizes[:, None]
        return logits.masked_fill(valid.logical_not(), -torch.inf)
