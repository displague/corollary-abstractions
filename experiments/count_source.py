"""Frozen CNN votes and inspectable noun paths, only at Chat's offline fallback."""
from dataclasses import dataclass
import ctypes

import torch

from dialogue import Chat
import counted_classes as classes
import inventory_native as native
import inventory_reader as reader


ARMS = ("symbolic", "selected", "single", "ungated", "articles")
ARTICLES = frozenset(("a", "an"))  # The existing lexicon encodes both as one.


@dataclass(frozen=True)
class Policy:
    arm: str
    models: tuple
    index: object

    def __post_init__(self):
        if self.arm not in ARMS:
            raise ValueError("Unregistered comparison")
        expected = () if self.arm == "symbolic" else reader.SEEDS
        if tuple(m.seed for m in self.models) != expected:
            raise ValueError("Expected the three fixed seeds or the lexical control")


@torch.inference_mode()
def vote(model, words):
    """Read the gate and quantity tags. Share the ordinary native margin guard."""
    cpu = getattr(model, "reference", model)
    ids = reader.inputs([words], cpu.vocab, cpu.blind)
    if model is not cpu:
        model.calls += 1
        try:
            scores = model.logits(ids[0].tolist())
            native._decide(scores, words)
            good, tags = native._arrays(scores)
            return bool(good.argmax()), tags[:len(words)].argmax(1).tolist()
        except (ValueError, OverflowError, ctypes.ArgumentError, OSError):
            model.fallbacks += 1
    good, tags = cpu(ids)
    return bool(good.argmax().item()), tags[0, :, :len(words)].argmax(0).tolist()


def noun(words, start, limit, index):
    for stop in range(min(limit, start+3), start, -1):
        span = words[start:stop]
        if all(w.isalpha() for w in span) and index.known(" ".join(span)):
            return stop
    return None


def resolve(raw, policy, boundary=0):
    """An optional boundary requires counts on the left and the query on the right."""
    if not raw.isascii() or len(raw) > 600:
        return None
    words = reader.tokens(raw)
    locations = [i for i, w in enumerate(words) if reader.number(w) is not None]
    if len(locations) < 2 or len(words) > reader.WIDTH:
        return None
    if policy.models:
        votes = [vote(model, words) for model in policy.models]
        if policy.arm != "ungated" and sum(ok for ok, _ in votes) < 2:
            return None
        if policy.arm != "articles":
            locations = [i for i in locations if words[i] not in ARTICLES
                         or sum(tags[i] == 1 for _, tags in votes) >= 2]
    if len(locations) < 2 or (boundary and locations[-1] >= boundary):
        return None
    tags = [0]*len(words)
    for i, end in zip(locations, locations[1:]+[boundary or len(words)], strict=True):
        stop = noun(words, i+1, end, policy.index)
        if stop is None:
            return None
        tags[i] = 1
        tags[i+1:stop] = [2]*(stop-i-1)

    # Let the original decoder enforce every other numeric and format
    # constraint. Only articles voted background lose their numeric ID.
    surface = tuple("_" if w in ARTICLES and tag == 0 else w
                    for w, tag in zip(words, tags, strict=True))
    best = None
    for i in range(boundary or stop, len(words)):
        end = noun(surface, i, len(words), policy.index)
        if end is None:
            continue
        labels = tags.copy()
        labels[i:end] = [3]*(end-i)
        proposal = reader.decode(surface, labels)
        counted = classes.count(proposal, policy.index)
        if counted is None:
            continue
        included = tuple(bool(path) for _, _, path in counted.parts)
        if best is not None and best[0] != included:
            return None
        if best is None or end-i > best[1]:
            best = included, end-i, counted
    return best[2] if best else None


class Attempt:
    fallback_only = True

    def __init__(self, policy):
        self.policy = policy
        self.reset()

    def reset(self):
        self.previous = self.unanswered = self.trace = None

    def reply(self, raw):
        counted = resolve(raw, self.policy)
        source = raw
        prior = False
        if counted is None and self.previous and self.policy.arm != "single":
            source = self.previous
            counted = resolve(source+" "+raw, self.policy, len(reader.tokens(source)))
            prior = True
        if counted is None:
            self.unanswered = raw
            return None
        self.trace = dict(source=source, prior=prior, target=counted.category,
                          parts=counted.parts, total=counted.total)
        origin = "preceding" if prior else "current"
        return str(counted.total), (f'I used your {origin} message, “{source}”\n'
                                   + counted.explain(self.policy.index))


class Trial(Chat):
    """Give an experimental fallback access to one adjacent unanswered turn only."""
    def __init__(self, policy):
        super().__init__(candidate=Attempt(policy))

    def reply(self, text):
        pending = self.candidate.unanswered
        self.candidate.reset()
        if pending and self.recent and self.recent[-1][0] == pending:
            self.candidate.previous = pending
        try:
            return super().reply(text)
        finally:
            self.candidate.previous = None


def factory(candidate=None):
    return Chat() if candidate is None else Trial(candidate)
