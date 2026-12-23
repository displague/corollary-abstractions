"""An offline reader for a single requested calculation or a missing argument.

Exchange local contexts only along exact spelling links. The neural reader sees
mentions and syntax. Only the integer executor receives literal quantities.
"""
from hashlib import sha256
from io import BytesIO
import math

import torch
from torch import nn

from operation_program import Program, Python
from quantity_literals import NUM, SLOTS, WIDTH
import requested_program as base


ARMS = ("zero", "broken", "context", "linked")
SEEDS = (11, 23, 47)
MISSING = 4*SLOTS*SLOTS
FORMAT = "role-links-1"
FEATURES = 12


def bridge(words, start, positions, arm):
    """Distribute each repeated word's context over nearby quantity mentions.

    Anchor on occurrences outside the final sentence when possible. A word
    common to many facts gives little identifying information. The weights
    depend only on masked token order and identity, including unseen words.
    """
    edges = [[0.]*WIDTH for _ in range(SLOTS)]
    if arm in ("zero", "context"):
        return edges
    occurrences = {}
    for index, word in enumerate(words):
        if word != NUM:
            occurrences.setdefault(word, []).append(index)
    anchors = list(range(len(positions)))
    if arm == "broken":
        # Preserve the within-request distribution, scramble the recipient.
        # No magnitude, gold permutation or sample number enters this hash.
        key = sha256(" ".join(words).encode()).digest()
        anchors.sort(key=lambda i: key[i])
    for group in occurrences.values():
        if len(group) < 2:
            continue
        source = [i for i in group if i < start]
        targets = [i for i in group if i >= start]
        for j in targets or group:
            other = source if targets and source else [i for i in group if i != j]
            distances = [min(abs(pos-i) for i in other) for pos in positions]
            weights = [math.exp(-0.65*(d-1)) if d <= 8 else 0. for d in distances]
            total = sum(weights)
            if total:
                for slot, w in enumerate(weights):
                    edges[anchors[slot]][j] = w / total / len(other)
    return edges


def encode(sample, vocab, arm):
    text, start = sample
    if arm not in ARMS or not 0 <= start < len(text.words) <= WIDTH:
        raise ValueError("Unexpected role input")
    words = text.words
    if arm == "context":
        # Keep literal positions even when the last sentence includes a number.
        words = tuple(w if i < start or w == NUM else None for i, w in enumerate(words))
    pos = text.positions
    if not 2 <= len(pos) <= SLOTS:
        raise ValueError("Invalid operand count")
    n = len(words)
    ids = [vocab.get(w, 1) for w in words] + [0]*(WIDTH-n)
    previous, query = set(words[:start]), set(words[start:])
    shared = (previous & query) - {NUM, None}
    mentioned = [i for i in range(start, n) if words[i] in shared]
    features = [(i/n, (n-i)/WIDTH, i >= start, w == NUM, w in shared,
                 w is not None and w != NUM and words.count(w) > 1,
                 i == start, i == n-1, (i-start)/max(1, n-start) if i >= start else 0.,
                 bool(mentioned and i == mentioned[0]), bool(mentioned and i == mentioned[-1]),
                 i in pos and i < start) for i, w in enumerate(words)]
    features.extend([(0.,)*FEATURES]*(WIDTH-n))
    return ids, features, list(pos)+[-1]*(SLOTS-len(pos)), bridge(words, start, pos, arm)


def tensors(samples, vocab, arm):
    return tuple(torch.tensor(x) for x in zip(*(encode(s, vocab, arm) for s in samples)))


class Reader(nn.Module):
    def __init__(self, vocab, arm, seed):
        if arm not in ARMS or seed not in SEEDS:
            raise ValueError("Unexpected reader")
        super().__init__()
        self.vocab, self.arm, self.seed = vocab, arm, seed
        self.embedding = nn.Embedding(len(vocab)+2, 16, padding_idx=0)
        self.local = nn.Conv1d(16+FEATURES, 32, 5, padding=2)
        self.context = nn.Conv1d(32, 32, 5, padding=4, dilation=2)
        self.drop = nn.Dropout(.12)
        self.anchor = nn.Linear(64, 32)
        self.request = nn.Linear(64, 40)
        self.left = nn.Linear(32, 40)
        self.right = nn.Linear(32, 40)
        self.order = nn.Linear(1, 40)
        self.head = nn.Linear(40, 4)
        self.missing = nn.Linear(40, 1)

    def forward(self, ids, features, pos, edges):
        n = int(ids.ne(0).sum(1).max())
        ids, features = ids[:, :n], features[:, :n]
        mask = ids.eq(0).unsqueeze(1)
        x = torch.cat((self.drop(self.embedding(ids)), features), dim=-1)
        h = self.local(x.transpose(1, 2)).relu().masked_fill(mask, 0.)
        h = self.drop((h+self.context(h)).relu()).masked_fill(mask, 0.)
        question = features[:, :, 2].bool().unsqueeze(1)
        pooled = torch.cat((h.masked_fill(question, 0.).amax(-1),
                            h.masked_fill(question.logical_not(), 0.).amax(-1)), -1)
        points = h.gather(2, pos.clamp_min(0)[:, None, :].expand(-1, 32, -1)).transpose(1, 2)
        linked = edges[:, :, :n].bmm(h.transpose(1, 2))
        context = self.anchor(torch.cat((points, linked), -1)).relu()
        before = pos[:, :, None] < pos[:, None, :]
        state = (self.request(pooled)[:, None, None] + self.left(context)[:, :, None]
                 + self.right(context)[:, None, :] + self.order(before.unsqueeze(-1).float()))
        scores = self.head(state.relu()).permute(0, 3, 1, 2)
        valid = pos >= 0
        distinct = (before | before.transpose(1, 2)) & valid[:, :, None] & valid[:, None, :]
        legal = torch.stack((before & distinct, distinct, before & distinct, distinct), 1)
        programs = scores.masked_fill(legal.logical_not(), -torch.inf).flatten(1)
        alternatives = state.masked_fill(distinct.logical_not().unsqueeze(-1), -torch.inf)
        missing = self.missing(alternatives.amax(dim=(1, 2)).relu())
        return torch.cat((programs, missing), -1)

    @torch.inference_mode()
    def infer(self, raw):
        sample = base.prepare(raw)
        if sample is None:
            return None, None
        scores = self(*tensors([sample], self.vocab, self.arm))[0]
        if scores.isnan().any() or not scores.max().isfinite():
            return None, None
        index = int(scores.argmax())
        if index == MISSING:
            return "missing", None
        op, pair = divmod(index, SLOTS*SLOTS)
        program = (op, *divmod(pair, SLOTS))
        return Program.decode(program).execute(sample[0].values, Python), program


def load(blob, key, row):
    if sha256(blob).hexdigest() != row["sha256"] or len(blob) != row["bytes"]:
        raise ValueError("Changed role weights")
    data = torch.load(BytesIO(blob), weights_only=True, map_location="cpu")
    arm, seed, vocab = data["arm"], data["seed"], data["vocab"]
    if (data["format"] != FORMAT or f"{arm}-{seed}" != key
            or sorted(vocab.values()) != list(range(2, len(vocab)+2)) or vocab[NUM] != 2):
        raise ValueError("Unexpected role weights")
    with torch.random.fork_rng(devices=[]):
        model = Reader(vocab, arm, seed)
    model.load_state_dict(data["state"])
    if (sum(t.numel() for t in model.parameters()) != row["parameters"]
            or not all((t.abs() <= 64).all() for t in model.parameters())):
        raise ValueError("Invalid model")
    return model.eval().requires_grad_(False)
