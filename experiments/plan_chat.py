"""Experiment inside offline Chat. One complete-plan vote for every eligible opening."""
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction

import torch

from operation_program import Op, Program, Python
import plan_model as model
import portion_chat as prior
from quantity_literals import Problem, parse


def majority(votes, size):
    for plan, count in Counter(votes).items():
        if 2*count > size:
            return plan
    return model.NONE


@dataclass(frozen=True)
class Panel:
    models: tuple
    view: str = "full"

    @torch.inference_mode()
    def __call__(self, text):
        row = model.encode(text, self.models[0].vocab, self.view)
        inputs = model.tensors([row])
        options = model.plans(len(text.values))
        votes = []
        for reader in self.models:
            scores = reader(*inputs)[0, :len(options)]
            if not torch.isfinite(scores).all():
                raise ValueError("Invalid plan scores")
            indices, = torch.where(scores == scores.max())
            if len(indices) == 1:
                votes.append(options[indices.item()])
        return majority(votes, len(self.models))


@dataclass(frozen=True)
class Policy(prior.Policy):
    opening: Panel | None = None


class Problems(prior.Portions):
    def reply(self, raw, **kwargs):
        if self.session.local:
            raise ValueError("Offline comparison only")
        if self.original.problem is not None:
            return super().reply(raw, **kwargs)
        text = parse(raw)
        if not model.accepts(text):
            return super().reply(raw, **kwargs)
        if self.session.policy.protect_new and not self.session.request(raw):
            return None
        plan = self.session.policy.opening(text)
        self.session.path["plan"] = plan
        return self.apply_plan(plan, text)

    def apply_plan(self, plan, text):
        if plan not in model.plans(len(text.values)):
            raise ValueError("Unbound reading")
        op, i, j, d, target = plan
        if op in ("none", "missing"):
            return ("What else do we know about how those quantities are related?",
                    "I couldn't establish a calculation from the quantities given.")
        if (op == "div" and not text.values[j]) or (d >= 0 and not text.values[d]):
            return "I can't divide by zero.", "I left the quantities unchanged."
        unit = ""
        if op in ("mul", "ratio"):
            problem = Problem(text, ("new", i, j, d), target)
            result, expression = problem.compute()
            unit = text.unit(target)
            self.original.source = text.unit(problem.source)
            self.original.output = unit
            self.original.problem = problem
            self.original.share = None
            self.clear_shares()
            self.session.path["word"] = "opened"
        else:
            kind, symbol = {"add": (Op.ADD, "+"), "sub": (Op.SUBTRACT, "−"),
                            "div": (Op.DIVIDE, "÷")}[op]
            x, y = text.values[i], text.values[j]
            result = Program(kind, i, j).execute(text.values, Python)
            if result is None:
                if kind != Op.DIVIDE:
                    raise ValueError("Invalid arithmetic")
                result = Fraction(x, y)
            expression = f"{x} {symbol} {y}"
        answer = prior._quantity(result, unit)
        # As in the existing standalone program path, keep the work in the basis.
        reply = f"I get {answer} from {expression}." if op in ("ratio", "mul") else answer
        return reply, f"I read that as {expression} = {answer}."


class Trial(prior.Trial):
    def _clear(self):
        super()._clear()
        self.problems = Problems(self.problems.original, self)


def factory(candidate=None):
    return Trial(candidate) if isinstance(candidate, Policy) else prior.factory(candidate)
