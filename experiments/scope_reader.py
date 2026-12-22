"""Optional owner reader with distinct speaker and embedded uncertainty."""

from math import log

import torch
from torch import nn

from owned import Reading, ReportReading
from owner_reader import CLASSES, DIRECTORY as BASE, Panel, ROLES, SEEDS, Reader, encode

DIRECTORY = BASE.with_name("report-readers")
ARMS = ("head", "full", "coarse")
ASSERT = CLASSES.index(("assert", "individual", "attributed"))
UNCERTAIN = CLASSES.index(("uncertain", "individual", "attributed"))
SPLIT = (UNCERTAIN, len(CLASSES), len(CLASSES)+1)
FLAGS = {ASSERT: (False, False), UNCERTAIN: (True, False),
         SPLIT[1]: (False, True), SPLIT[2]: (True, True)}
LABELS = CLASSES + (CLASSES[UNCERTAIN], CLASSES[UNCERTAIN])


class Detailed(Reader):
    def __init__(self, vocab, arm):
        super().__init__(vocab, arm)
        self.intent[-1] = nn.Linear(self.intent[-1].in_features, len(LABELS))

    @torch.inference_mode()
    def classify(self, turn):
        intent, links = self(*[torch.tensor([v]) for v in encode(turn, self.vocab)])
        if not torch.isfinite(intent).all() or not torch.isfinite(links).all():
            return None
        prob, idx = intent[0].softmax(0).max(0)
        if prob < .80:
            return None
        i = idx.item()
        if LABELS[i] is None:
            return "other"
        act, scope, source = LABELS[i]
        required = (True, True, act != "ask", scope == "individual", source == "attributed")
        confidence, pos = links[0].softmax(0).max(0)
        if any(use and p < .60 for use, p in zip(required, confidence.tolist(), strict=True)):
            return None
        fields = [j if use else -1 for j, use in zip(pos.tolist(), required, strict=True)]
        if i in FLAGS:
            tentative, possible = FLAGS[i]
            return ReportReading(act, scope, source, *fields, tentative=tentative, possible=possible)
        return Reading(act, scope, source, *fields)


def build(vocab, arm):
    if arm not in ARMS:
        raise ValueError("Unknown report arm")
    return (Reader if arm == "coarse" else Detailed)(vocab, arm)


def initialize(parent, arm):
    net = build(parent.vocab, arm)
    state = parent.state_dict()
    if arm != "coarse":
        for k in ("intent.2.weight", "intent.2.bias"):
            t = state[k]
            state[k] = torch.cat((t, t[[UNCERTAIN, UNCERTAIN]]))
        state["intent.2.bias"][list(SPLIT)] -= log(len(SPLIT))
    net.load_state_dict(state)
    if arm == "head":
        net.requires_grad_(False)
        net.intent.requires_grad_(True)
    return net


def load(directory, arm, seed):
    d = torch.load(directory/f"{arm}-{seed}.pt", map_location="cpu", weights_only=True)
    if (d["version"], d["arm"], d["seed"], d["roles"], d["classes"], d["flags"]) != (
            1, arm, seed, ROLES, CLASSES, FLAGS):
        raise ValueError("Unexpected report checkpoint")
    model = build(d["vocab"], arm)
    model.load_state_dict(d["state"])
    return model.eval()


def register(registry, root, *, default="full"):
    if default not in ARMS:
        raise ValueError("Unknown report reader")
    for arm in sorted(ARMS, key=lambda k: k != default):
        registry.register("owners", 1, arm, lambda arm=arm: Panel(
            [load(root/DIRECTORY.name, arm, seed) for seed in SEEDS]))
