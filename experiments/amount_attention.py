"""ADR 0074. Condition interpretations on a quantity and return full-turn addresses."""

from dataclasses import replace

import torch
from torch import nn

import qualifier_reader as old
from qualifier_reader import Binding, KINDS, SEEDS, decode, resolve

ARMS = ("local", "attention")
DIRECTORY = old.DIRECTORY.with_name("amount-readers")


def view(turn, arm):
    """A structural control. Compute repetition and all other features after slicing."""
    if arm not in ARMS or len(turn.quantities) != 1:
        raise ValueError("Expected one amount")
    if arm == "attention":
        return turn, 0
    n, amount = turn.quantities[0]
    stops = [i for i, token in enumerate(turn.tokens) if token in (".", "!", "?")]
    start = 1 + max((i for i in stops if i < n), default=-1)
    end = 1 + min((i for i in stops if i > n), default=len(turn.tokens)-1)
    return replace(turn, tokens=turn.tokens[start:end], capitals=turn.capitals[start:end],
                   quantities=((n-start, amount),)), start


def encode(turn, vocab, english, arm):
    span, offset = view(turn, arm)
    rows = old.encode(span, vocab, english, "sentence")
    if sum(row[0] == 2 for row in rows) != 1 or rows[span.quantities[0][0]][0] != 2:
        raise ValueError("Ambiguous number address")
    return rows, offset


class Local(old.Qualifier):
    @torch.inference_mode()
    def classify(self, turn):
        if len(turn.quantities) != 1:
            return None
        try:
            rows, offset = encode(turn, self.vocab, self.english, self.arm)
        except ValueError:
            return None
        vote = decode(*self(torch.tensor([rows])))
        if vote is None or any(p >= 0 and not rows[p][0] for p in vote.positions):
            return None
        return Binding(vote.kind, tuple(p+offset if p >= 0 else p for p in vote.positions))


class Attention(Local):
    """The masked number state queries the full turn, including the other sentence."""

    def forward(self, x):
        ids = x[:, :, 0]
        data = torch.cat((self.words(ids), self.external[x[:, :, 1]], x[:, :, 2:4].float()), -1)
        encoded = self.encoder(data)[0]
        h = self.read(torch.cat((encoded, x[:, :, 4:].float()), -1))[0]
        pad = ids.eq(0).unsqueeze(-1)
        anchor = h.masked_fill(ids.ne(2).unsqueeze(-1), 0).sum(1)
        logits = (self.keys(h)*self.query(anchor).unsqueeze(1)).sum(-1, keepdim=True)
        attention = (logits / 4).masked_fill(pad, -1e4).softmax(1)
        summary = torch.cat((anchor, (attention*h).sum(1)), dim=-1)
        roles = self.pointer(h + self.context(summary).unsqueeze(1))
        return self.intent(summary), roles.masked_fill(pad, -1e4)


def build(root, arm, seed):
    if arm not in ARMS or seed not in SEEDS:
        raise ValueError("Unknown amount reader")
    cls = Attention if arm == "attention" else Local
    net, parent = old.frozen(root, "frozen", seed, reader_type=cls)
    net.read = nn.GRU(83, 32, bidirectional=True, batch_first=True)
    net.intent[-1] = nn.Linear(48, len(KINDS))
    if arm == "attention":
        net.keys = nn.Linear(64, 16, bias=False)
        net.query = nn.Linear(64, 16)
        net.context = nn.Linear(128, 64, bias=False)
    net.arm = arm
    return net, parent


def path(root, arm, seed):
    if arm not in ARMS or seed not in SEEDS:
        raise ValueError("Unknown amount reader")
    return root/DIRECTORY.name/f"{arm}-{seed}.pt"


def metadata(arm, seed, parent, examples):
    return dict(old.metadata(arm, seed, parent, examples), architecture="amount-1")


def load(root, arm, seed, examples):
    net, parent = build(root, arm, seed)
    checkpoint = torch.load(path(root, arm, seed), weights_only=True, map_location="cpu")
    weights = checkpoint.pop("state")
    if checkpoint != metadata(arm, seed, parent, examples):
        raise ValueError("Incompatible amount checkpoint")
    for key, p in net.named_parameters():
        v = weights[key]
        if v.dtype != p.dtype or not torch.isfinite(v).all() or (not p.requires_grad and not torch.equal(v, p)):
            raise ValueError("Invalid or changed amount weights")
    net.load_state_dict(weights)
    return net.eval()


class First:
    def __init__(self, models, prior):
        self.models, self.prior = tuple(models), prior

    def classify(self, turn):
        if len(turn.quantities) == 1:
            result = resolve(turn, [m.classify(turn) for m in self.models])
            if result is not None:
                return result
        return self.prior.classify(turn)


def register(registry, root, prior, audits):
    for arm in ARMS:
        def create(arm=arm, digest=audits[arm]["digest"]):
            return First([load(root, arm, seed, digest) for seed in SEEDS], prior)
        registry.register("owners", 1, "amount-"+arm, create)
