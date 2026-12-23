"""Keep learned group boundaries separate from the lexical lookup. BOUNDARY-COUNTS.md."""
from dataclasses import dataclass
from statistics import multimode

import count_source as prior
from count_source import classes, reader


def project(term, mode, index):
    words = term.split()
    if mode == "whole":
        return term
    if mode == "last":
        return words[-1]
    if mode == "suffix":
        for i in range(len(words)):
            suffix = " ".join(words[i:])
            if index.known(suffix):
                return suffix
        return term
    raise ValueError("Unknown projection")


@dataclass(frozen=True)
class Strategy:
    fits: prior.Policy
    method: str
    history: bool = True

    def __post_init__(self):
        if self.fits.arm != "selected" or self.method not in ("whole", "suffix", "last"):
            raise ValueError("Use the selected three fits and a registered projection")


def parse(words, votes, boundary):
    if len(votes) != 3 or sum(ok for ok, _ in votes) < 2:
        return None
    tags = []
    for column in zip(*(v[1] for v in votes), strict=True):
        modes = multimode(column)
        if len(modes) != 1:
            return None
        tags.append(modes[0])
    if len(tags) != len(words):
        raise ValueError("Missing tag")
    if boundary and (3 in tags[:boundary] or any(t in (1, 2) for t in tags[boundary:])):
        return None
    clean = tuple("_" if w in prior.ARTICLES and tag == 0 else w
                  for w, tag in zip(words, tags, strict=True))
    return reader.decode(clean, tags)


def interpret(raw, strategy, boundary=0):
    if not raw.isascii() or len(raw) > 600:
        return None
    words = reader.tokens(raw)
    if len(words) > reader.WIDTH or sum(reader.number(w) is not None for w in words) < 2:
        return None
    policy = strategy.fits
    proposal = parse(words, [prior.vote(m, words) for m in policy.models], boundary)
    if not proposal:
        return None
    target, items = proposal

    def lookup(term):
        return project(term, strategy.method, policy.index)

    counted = classes.count((lookup(target), [(n, lookup(item)) for n, item in items]), policy.index)
    return (proposal, counted) if counted else None


class Attempt(prior.Attempt):
    def reply(self, raw):
        result = interpret(raw, self.policy)
        source, previous = raw, False
        if not result and self.previous and self.policy.history:
            source, previous = self.previous, True
            result = interpret(source+" "+raw, self.policy, len(reader.tokens(source)))
        if not result:
            self.unanswered = raw
            return None
        (category, items), counted = result
        parts = [(n, term, item, path) for (_, term), (n, item, path) in zip(items, counted.parts, strict=True)]
        self.trace = dict(source=source, prior=previous, target=category, query=counted.category,
                          parts=parts, total=counted.total)
        origin = "preceding" if previous else "current"
        mapping = ", ".join(f"“{term}” as “{item}”" for _, term, item, _ in parts)
        return str(counted.total), (f'I used your {origin} message, “{source}”\n'
                                   f'I looked up “{category}” as “{counted.category}” and read {mapping}. '
                                   'Dropping a modifier can change the meaning.\n'
                                   + counted.explain(self.policy.fits.index))


class Trial(prior.Trial):
    def __init__(self, strategy):
        prior.Chat.__init__(self, candidate=Attempt(strategy))


def factory(candidate=None):
    if isinstance(candidate, Strategy):
        return Trial(candidate)
    return prior.factory(candidate)
