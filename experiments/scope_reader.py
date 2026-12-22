"""Optional owner reader with distinct speaker and embedded uncertainty."""

from dataclasses import asdict, replace
from math import log

import torch
from torch import nn

from owned import CheckAssertion, Reading, ReportReading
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


class DisputePanel(Panel):
    """Keep the majority decision. Shared positions can justify a question only."""
    def __init__(self, models, *, partial):
        super().__init__(models)
        self.partial = partial

    def decide(self, votes):
        # Check each address before hashing votes. Python otherwise merges False with 0.
        for v in votes:
            if v is None or (type(v) is str and v == "other"):
                continue
            if (type(v) not in (Reading, ReportReading)
                    or any(type(i) is not int for i in (v.owner, v.speaker, v.name, v.unit, v.number))
                    or (isinstance(v, ReportReading)
                        and (type(v.possible) is not bool or type(v.tentative) is not bool))):
                return None
        result = super().decide(votes)
        if result is not None:
            if (type(result) is Reading and result.act == "assert"
                    and result.scope == "individual" and result.source == "direct"):
                return CheckAssertion(**asdict(result), split=False)
            return result
        active = [v for v in votes if v is not None]
        if (not self.partial or len(active) < 2
                or any(type(v) is not Reading or v.source != "direct" or v.scope != "individual"
                       for v in active)
                or {v.act for v in active} != {"assert", "correct"}):
            return None
        assertions = {replace(v, act="assert") for v in active}
        if len(assertions) == 1:
            return CheckAssertion(**asdict(assertions.pop()), split=True)
        return None


class SupportedPanel(DisputePanel):
    """A dissenting source, stance or address prevents opening a new dispute."""
    def __init__(self, models, *, strict=False):
        super().__init__(models, partial=True)
        self.strict = strict

    def decide(self, votes):
        result = super().decide(votes)
        check = isinstance(result, CheckAssertion)
        correction = (self.strict and type(result) is Reading and result.act == "correct"
                      and result.source == "direct" and result.scope == "individual")
        if not (check or correction):
            return result
        assertion = Reading("assert", "individual", "direct", result.name, result.unit,
                            result.number, result.owner, result.speaker)
        compatible = (assertion, replace(assertion, act="correct"), None)
        if any(v not in compatible for v in votes):
            return assertion if check else None
        if correction and not all(v == result for v in votes):
            return CheckAssertion(**asdict(assertion), split=True)
        return result


def register(registry, root, *, default="full"):
    policies = ("clarify", "supported", "strict")
    if default not in (*ARMS, *policies):
        raise ValueError("Unknown report reader")
    def factory(arm):
        source = "full" if arm in policies else arm
        fits = [load(root/DIRECTORY.name, source, seed) for seed in SEEDS]
        if arm in ("supported", "strict"):
            return SupportedPanel(fits, strict=arm == "strict")
        return DisputePanel(fits, partial=True) if arm == "clarify" else Panel(fits)
    for arm in sorted((*ARMS, *policies), key=lambda k: k != default):
        registry.register("owners", 1, arm, lambda arm=arm: factory(arm))
