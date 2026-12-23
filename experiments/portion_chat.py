"""Offline action and quantity reader over the existing Chat word problem."""
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json

import torch

import asking_chat
import expression_engine
import portion_fit as fit
import program_native
import program_replay as ref
from quantity_chat import _quantity
from quantity_literals import NUM, parse


PIN = "4bc317b40c2d89d18b987673762302a43f6d8715fa8c3d795d6d7fcc454736e9"
ROOT = ref.replay.ROOT
PEOPLE = ("user", "assistant")


@dataclass(frozen=True)
class Decision:
    action: str
    links: tuple = ()


@dataclass(frozen=True)
class Panel:
    arm: str
    models: tuple
    labels = fit

    @torch.inference_mode()
    def __call__(self, seq):
        x = torch.tensor([fit.encode(seq, self.models[0].vocab, self.arm)])
        votes = []
        for model in self.models:
            actions, roles = model(x)
            values = [actions[0], *(roles[0, i] for i, w in enumerate(seq) if w == NUM)]
            winners = []
            for scores in values:
                if not torch.isfinite(scores).all():
                    raise ValueError("Invalid output")
                indices, = torch.where(scores == scores.max())
                if len(indices) != 1:
                    break
                winners.append(indices.item())
            if len(winners) == len(values):
                votes.append(Decision(self.labels.ACTIONS[winners[0]],
                                      tuple(self.labels.LINKS[i] for i in winners[1:])))
        for decision, count in Counter(votes).items():
            if 2*count > len(self.models):
                return decision
        return Decision("unclear")


@dataclass(frozen=True)
class Policy(asking_chat.Policy):
    panel: Panel | None = None


@dataclass(frozen=True)
class Share:
    amount: int
    turn: int
    slot: int


def update(decision, values, total, shares, focus, turn, *, people=PEOPLE):
    """Validate an entire utterance before returning any candidate writes."""
    if (decision.action not in ("allocate", "revise") or len(values) != len(decision.links)
            or type(turn) is not int or turn < 1 or type(total) is not int or total < 0
            or any(type(n) is not int or n < 0 for n in values)):
        return None
    changes = {}
    for i, (owner, n) in enumerate(zip(decision.links, values, strict=True)):
        if owner == "ignore":
            continue
        if decision.action == "revise":
            if owner != "focus" or focus not in shares:
                return None
            owner = focus
        if owner not in people or owner in changes or not 0 <= n <= total:
            return None
        changes[owner] = Share(n, turn, i)
    revised = {**shares, **changes}
    if not changes or sum(s.amount for s in revised.values()) > total:
        return None
    return revised, next(iter(changes)) if len(changes) == 1 else None


class Portions(asking_chat.Problems):
    """A tentative split belongs only to the active problem in this session."""
    def __init__(self, original, session):
        super().__init__(original, session)
        self.shares = {}
        self.focus = None
        self.turn = 0

    def clear_shares(self):
        self.shares.clear()
        self.focus = None

    def interrupt(self):
        self.clear_shares()
        self.original.interrupt()

    def clarify(self):
        return ("Whose share should I use, and how much is it?",
                "I kept the whole calculation and any earlier shares.")

    def read(self, raw, policy):
        seq = fit.tokens(raw, self.source, self.output)
        return seq, policy.panel(seq) if seq else None

    def owners(self):
        return {"assistant": "me", "user": "you"}

    def reply(self, raw, **kwargs):
        if self.session.local:
            raise ValueError("Offline comparison only")
        problem = self.original.problem
        if problem is not None:
            seq, read = self.read(raw, self.session.policy)
            if seq:
                self.session.path["active"] = True
                self.session.path["portion"] = (read.action, read.links)
                if read.action != "pass":
                    return self.apply(problem, raw, seq, read)
        answer = super().reply(raw, **kwargs)
        if self.original.problem is not problem:
            self.clear_shares()
        return answer

    def apply(self, problem, raw, seq, read):
        source = self.source
        total = problem.text.values[problem.source]
        if read.action in ("allocate", "revise"):
            text = parse(raw)
            if not text or len(text.values) != seq.count(NUM):
                return self.clarify()
            who = self.owners()
            proposal = update(read, text.values, total, self.shares, self.focus, self.turn, people=who)
            if proposal is None:
                return self.clarify()
            self.shares, self.focus = proposal
            items = [f"{_quantity(s.amount, source)} for {who[k]}" for k, s in self.shares.items()]
            return ("I'll assume " + " and ".join(items) + ".",
                    f"The whole is still {_quantity(total, source)}.")
        if read.action not in ("ask_whole", *("ask_"+k for k in self.owners())) or NUM in seq:
            return self.clarify()
        owner = read.action.removeprefix("ask_")
        if owner == "whole":
            result, expression = problem.compute()
            explanation = "I used the whole amount."
        elif owner in self.shares:
            s = self.shares[owner]
            result, expression = problem.compute(s.amount)
            self.focus = owner
            whose = {"user": "your", "assistant": "my"}.get(owner, self.owners()[owner]+"'s")
            explanation = (f"I used {whose} assumed share of {_quantity(s.amount, source)} "
                           f"from message {s.turn}, amount {s.slot+1}.")
        else:
            return self.clarify()
        return (f"I get {_quantity(result, self.output)} from {expression}.",
                explanation+f" The whole is {_quantity(total, source)}.")


class Trial(asking_chat.Trial):
    def _clear(self):
        super()._clear()
        self.problems = Portions(self.problems.original, self)

    def reply(self, text):
        # Count messages intercepted by earlier tools as well. Reset replaces Portions.
        self.problems.turn += 1
        return super().reply(text)


def factory(candidate=None):
    return Trial(candidate) if isinstance(candidate, Policy) else asking_chat.factory(candidate)


def policies():
    text = (ROOT/"portion_fit.json").read_text(encoding="utf8")
    if sha256(text.encode()).hexdigest() != PIN:
        raise ValueError("Changed action fit receipt")
    models = fit.load(ROOT/"portion-fits", json.loads(text))
    original = ref.policy()
    guard = program_native.Guarded(original.original.base.arithmetic, expression_engine.BINARY)
    guard.audit = False
    base = program_native.install(original, guard)
    result = {"base": base}
    for arm in fit.ARMS:
        voters = tuple(models[f"{arm}-{seed}"] for seed in fit.SEEDS)
        result[arm] = Policy(**vars(base), panel=Panel(arm, voters))
        for seed, model in zip(fit.SEEDS, voters, strict=True):
            result[f"{arm}-{seed}"] = Policy(**vars(base), panel=Panel(arm, (model,)))
    return result
