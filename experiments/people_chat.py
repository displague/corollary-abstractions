"""Experimental identity-preserving follow-ups inside the offline Chat session."""
from dataclasses import dataclass

import people_fit as fit
import plan_chat as prior
from portion_chat import Decision, Panel as Previous


class Panel(Previous):
    labels = fit


@dataclass(frozen=True)
class Policy(prior.Policy):
    view: str = "ordered"
    merge_names: bool = False


def resolve(read, addresses):
    """An invalid local pointer invalidates the entire prediction."""
    bindings = dict(zip(fit.SLOTS, addresses))
    try:
        action = read.action
        if action.removeprefix("ask_") in fit.SLOTS:
            action = "ask_"+bindings[action[4:]]
        links = tuple(bindings[k] if k in fit.SLOTS else k for k in read.links)
    except KeyError:
        return Decision("unclear")
    return Decision(action, links)


class Problems(prior.Problems):
    addresses = ()

    def read(self, raw, policy):
        seq, names = fit.anonymize(raw, self.source, self.output, policy.view)
        self.addresses = tuple("named:*" if policy.merge_names else "named:"+k for k in names)
        if not seq:
            return (), None
        return seq, resolve(policy.panel(seq), self.addresses)

    def owners(self):
        result = super().owners()
        for key in (*self.shares, *self.addresses):
            if key.startswith("named:"):
                result[key] = key[6:].capitalize()
        return result


class Trial(prior.Trial):
    def _clear(self):
        super()._clear()
        self.problems = Problems(self.problems.original, self)


def factory(candidate=None):
    return Trial(candidate) if isinstance(candidate, Policy) else prior.factory(candidate)
