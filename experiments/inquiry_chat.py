"""One optional evidence decision after the ADR 0137 source ranker."""
from dataclasses import dataclass

import observation_chat as study
from event_roles import TOKEN
from word_problem_pairs import _UNSUPPORTED


@dataclass(frozen=True)
class Policy:
    name: str
    original: study.Method
    permit: object
    reject_new: bool = False
    hide_echo: bool = False

    @property
    def base(self):
        return self.original.base


def controls(models):
    overlap = models["overlap"]

    def eligible(source, question):
        words = tuple(w.lower() for w in source+question)
        return sum(int(good) for good, tags in overlap.base.decisions(words)) >= 2

    return dict(overlap=Policy("overlap", overlap, lambda s, q: True),
                closed=Policy("closed", overlap, lambda s, q: False),
                punctuation=Policy("punctuation", overlap, lambda s, q: "?" not in s),
                earlier=Policy("earlier", overlap, eligible),
                project=Policy("project", overlap, lambda s, q: True, True, True))


def projection(policy, raw, values):
    """After retrieval, vary new-digit refusal independently of echo removal."""
    if (policy.reject_new or policy.hide_echo) and _UNSUPPORTED.search(raw):
        return None
    def echo(word):
        return word.isdigit() and len(word) <= 8 and int(word) in values
    if policy.reject_new and any(t.isdigit() and not echo(t) for t in study.fit.tokens(raw)):
        return None
    if policy.hide_echo:
        return TOKEN.sub(lambda m: " " if echo(m.group()) else m.group(), raw)
    return raw


def choose(candidates, query):
    terms = {w.lower() for w in query}
    return max(candidates, key=lambda x: len(terms.intersection(w.lower() for w in x[2])))


class Attempt(study.Attempt):
    def __init__(self, policy):
        self.condition = policy
        super().__init__(policy.original)

    def reset(self):
        super().reset()
        self.decision = None

    def resolve(self, raw, candidates):
        query = study.fit.tokens(raw)
        row = choose(candidates, query)
        distance, _, terms, values = row
        allowed = self.condition.permit(terms, query)
        if type(allowed) is not bool:
            raise ValueError("Expected a binary admission decision")
        self.decision = dict(distance=distance, allowed=allowed, stage="rejected")
        if not allowed:
            return None
        raw = projection(self.condition, raw, values)
        if raw is None:
            self.decision["stage"] = "excluded amount"
            return None
        result = super().resolve(raw, [row])
        self.decision["stage"] = "program" if result else "no program"
        return result


class Trial(study.Trial):
    def __init__(self, policy):
        study.chat.typed.source.Chat.__init__(self, candidate=Attempt(policy))


def factory(candidate=None):
    if isinstance(candidate, Policy):
        return Trial(candidate)
    return study.factory(candidate)


def diagnose(reader, lines):
    result = []
    reader.reply("reset")
    if reader.local or reader.scale.assist:
        raise ValueError("Expected offline Chat")
    for i, text in enumerate(lines):
        reply = reader.reply(text)
        candidate = reader.candidate
        event = getattr(candidate, "decision", None)
        if event and not 1 <= event["distance"] <= min(i, 4):
            raise ValueError("Bad turn distance")
        result.append(dict(reply=reply, basis=reader.basis, decision=event,
                           trace=candidate.trace if candidate else None))
    return result
