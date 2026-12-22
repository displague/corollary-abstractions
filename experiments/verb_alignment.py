"""ADR 0079. Locate the verb associated with each participant, then compare domains."""
from functools import partial

import torch
from torch import nn

from owned import Participants
import participant_reader as base

ARMS = ("direct", "aligned")


class Aligned(base.Reader):
    def __init__(self, vocab, domains, weights):
        super().__init__(vocab, domains)
        self.addresses = nn.Linear(64, 8)
        self.weights = tuple(weights)

    def score(self, word):
        return sum(w*f for w, f in zip(self.weights, self.domains.get(word, base.MISSING), strict=True))

    def classify(self, turn):
        positions = self.predict(turn)
        if positions is None or len(set(positions)) != 8:
            return None
        name, unit, number, owner, a, b, x, y = positions
        if not all(0 <= i < len(turn.tokens) for i in positions):
            return None
        delta = self.score(turn.tokens[x]) - self.score(turn.tokens[y])
        if not delta:
            return None
        source, listener = (a, b) if delta > 0 else (b, a)
        return Participants(name, unit, number, owner, source, listener)


def constructor(arm, weights):
    if arm not in ARMS or len(weights) != base.lexicon.WIDTH:
        raise ValueError("Invalid alignment configuration")
    return partial(Aligned, weights=weights) if arm == "aligned" else base.Reader


def path(root, arm, seed):
    if arm not in ARMS or seed not in base.SEEDS:
        raise ValueError("Unknown alignment checkpoint")
    return root / "alignment-readers" / f"{arm}-{seed}.pt"


def metadata(arm, seed, digest, weights):
    return dict(version=1, arm=arm, seed=seed, digest=digest, wordnet=base.lexicon.SHA256,
                weights=weights if arm == "aligned" else None)


def load(root, arm, seed, domains, digest, weights):
    data = torch.load(path(root, arm, seed), weights_only=True, map_location="cpu")
    vocab = data["vocab"]
    if (data["meta"] != metadata(arm, seed, digest, weights)
            or sorted(vocab.values()) != list(range(3, len(vocab)+3))
            or not all(type(k) is str and type(v) is int for k, v in vocab.items())):
        raise ValueError("Changed alignment metadata")
    model = constructor(arm, weights)(vocab, domains)
    model.load_state_dict(data["state"], strict=True)
    if not all(torch.isfinite(p).all() for p in model.parameters()):
        raise ValueError("Nonfinite alignment reader")
    return model.eval()


def register(registry, root, audits, weights):
    def build(arm):
        domains = base.lexicon.load()
        return base.Panel([load(root, arm, s, domains, audits[arm]["digest"], weights)
                           for s in base.SEEDS])

    for arm in ARMS:
        registry.register("participants", 1, arm, lambda a=arm: build(a))
