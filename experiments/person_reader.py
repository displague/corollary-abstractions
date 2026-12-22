"""An optional speaker address, conditioned on saved people and frozen English tags."""

from hashlib import sha256

import torch
from torch import nn

import concept_reader
from concepts import LIMIT
from owned import Speaker
from owner_reader import SEEDS, Panel, encode

DIRECTORY = concept_reader.DIRECTORY.with_name("person-readers")
ARMS = ("masked", "memory", "grammar", "combined")
TAGS = 61


def inputs(example, vocab):
    turn = example.turn
    ids, ends, caps = encode(turn, vocab)
    people = [int(w in example.people) for w in turn.tokens]
    return ids, ends, caps, people + [0]*(LIMIT-len(people))


@torch.no_grad()
def features(base, ids, ends):
    if base.tags.out_features != TAGS:
        raise ValueError("Unexpected English feature shape")
    tags = base.tags(base.contextualize(ids, ends))[:, 1:].softmax(-1)
    return tags.masked_fill(ids[:, 1:].eq(0).unsqueeze(-1), 0.)


class Pointer(nn.Module):
    """Train only this network. The English tagger is an independent dependency."""
    def __init__(self, arm, vocab):
        super().__init__()
        if arm not in ARMS:
            raise ValueError("Unknown person condition")
        self.arm = arm
        self.vocab = vocab
        self.words = nn.Embedding(len(vocab)+3, 24, padding_idx=0)
        self.gru = nn.GRU(27+TAGS, 32, bidirectional=True, batch_first=True)
        self.choose = nn.Linear(64, 1)
        self.skip = nn.Linear(128, 1)

    def forward(self, ids, ends, caps, people, tags):
        if self.arm not in ("memory", "combined"):
            people = torch.zeros_like(people)
        if self.arm not in ("grammar", "combined"):
            tags = self.words.weight.new_zeros((*ids.shape, TAGS))
        flags = torch.stack((ends, caps, people), -1).float()
        h = self.gru(torch.cat((self.words(ids), flags, tags), -1))[0]
        pad = ids.eq(0)
        summary = torch.cat((h.masked_fill(pad[..., None], -1e4).amax(1),
                             h.masked_fill(pad[..., None], 0).sum(1)/(~pad).sum(1, keepdim=True)), -1)
        scores = self.choose(h).squeeze(-1).masked_fill(pad, -1e4)
        return torch.cat((scores, self.skip(summary)), dim=1)


class Reader:
    def __init__(self, network, base=None):
        self.network = network
        self.base = base
        if (network.arm in ("grammar", "combined")) != (base is not None):
            raise ValueError("Mismatched English dependency")

    @torch.inference_mode()
    def classify(self, example):
        data = [torch.tensor([x]) for x in inputs(example, self.network.vocab)]
        tagged = None
        if self.base is not None:
            rows = concept_reader.encode(example.turn.tokens, self.base.vocab)
            tagged = features(self.base, *(torch.tensor([x]) for x in rows))
        logits = self.network(*data, tagged)
        if (not isinstance(logits, torch.Tensor) or logits.shape != (1, LIMIT+1)
                or not logits.is_floating_point() or not torch.isfinite(logits).all()):
            return None
        score, pos = logits[0].softmax(0).max(0)
        if score >= .80 and pos.item() < len(example.turn.tokens):
            return Speaker(pos.item())


def load(root, arm, seed):
    path = root/DIRECTORY.name/f"{arm}-{seed}.pt"
    d = torch.load(path, weights_only=True, map_location="cpu")
    if (d["version"], d["arm"], d["seed"]) != (1, arm, seed):
        raise ValueError("Unexpected person checkpoint")
    net = Pointer(arm, d["vocab"])
    net.load_state_dict(d["state"])
    base = None
    if arm in ("grammar", "combined"):
        directory = root/concept_reader.DIRECTORY.name
        if sha256((directory/f"replay-{seed}.pt").read_bytes()).hexdigest() != d["english"]:
            raise ValueError("Changed English checkpoint")
        base = concept_reader.load(directory, "replay", seed)
    elif d["english"] is not None:
        raise ValueError("Unexpected dependency")
    return Reader(net.eval(), base)


def register(registry, root):
    for arm in ARMS:
        registry.register("speaker", 1, arm,
                          lambda arm=arm: Panel([load(root, arm, s) for s in SEEDS]))
