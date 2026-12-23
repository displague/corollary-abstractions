"""An offline experiment around the two existing arithmetic entry points."""
from dataclasses import dataclass

import binding_reader as binding


@dataclass(frozen=True)
class Policy:
    original: object
    decide: object
    protect_new: bool = True


class Problems:
    """Keep the original word problem state and the qualified native models."""
    def __init__(self, original, session):
        self.original = original
        self.session = session

    def __getattr__(self, key):
        return getattr(self.original, key)

    def reply(self, raw, **kwargs):
        previous = self.original.problem
        if previous is None and self.session.policy.protect_new and not self.session.request(raw):
            return None
        word = self.original.reply(raw, **kwargs)
        if previous is not None:
            self.session.path["active"] = True
        if word:
            self.session.path["word"] = ("unchanged" if self.original.problem is previous
                                         else "opened" if previous is None else "changed")
        return word


class Trial(binding.Trial):
    def __init__(self, policy):
        self.policy = policy
        super().__init__(policy.original)

    def _clear(self):
        super()._clear()
        self.problems = Problems(self.problems, self)
        self.paths = []

    def request(self, raw):
        if "ask" not in self.path:
            decision = self.policy.decide(raw, bool(self.recent))
            if type(decision) is not bool:
                raise ValueError("Expected a decision")
            self.path["ask"] = decision
        return self.path["ask"]

    def _proposal(self, raw):
        self.path["fallback"] = True
        if not self.request(raw):
            self.candidate.unanswered = raw
            return None
        return super()._proposal(raw)

    def reply(self, text):
        self.path = {}
        answer = super().reply(text)
        if self.recent:
            self.paths = [*self.paths[-4:], dict(self.path)]
        return answer


def factory(candidate=None):
    return Trial(candidate) if isinstance(candidate, Policy) else binding.factory(candidate)
