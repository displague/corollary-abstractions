"""Read only visible text. No access to scene files, expected decisions or branch IDs."""

from dataclasses import dataclass

from .policy import Decision, Entry, Query, decide, resolve


@dataclass(frozen=True)
class Prediction:
    action: int | str | None
    raw: object
    decision: Decision | None = None


def read(predict, lines, current, pending=None):
    """Use the same prefix for each independent query, even on a continuation."""
    readings = tuple(predict(line) for line in lines)
    question = predict(current if pending is None else pending[0])
    reply = predict(current) if pending is not None else None
    raw = (readings, question, reply)
    kind, owner, box, item, _ = question
    if kind != "ask":
        return Prediction(None, raw)
    facts = tuple(Entry(who, container, noun, n if what == "capacity" else None, i)
                  for i, (what, who, container, noun, n) in enumerate(readings)
                  if what in ("capacity", "other"))
    decision = decide(facts, Query(box, item, owner))
    if pending is not None:
        if reply[0] != "reply" or decision.kind != "ask":
            return Prediction(None, raw)
        decision = resolve(decision, reply[1])
    return Prediction(decision.action, raw, decision)


def nearest(vocab):
    """1-NN control. Same anonymous features, training draws and output checks as words.

    Minimize positional Hamming distance over tokens, capitalization and final s.
    First training draw wins ties. Copy that draw's pointer positions, not words.
    """
    from . import learn
    import torch

    class Retrieval:
        arm = "words"

        def __init__(self):
            self.vocab = vocab
            rows = learn.examples()
            (ids, features, targets), _ = learn.prepare(rows, vocab, self.arm)
            # Drop duplicate inputs, retaining first occurrence in the original order.
            order = {}
            for i, (tokens, _) in enumerate(rows):
                order.setdefault(learn.encode(tokens, vocab, self.arm), i)
            indices = list(order.values())
            self.targets = targets[indices]
            self.ids, self.features = ids[indices], features[indices]

        def __call__(self, ids, features):
            distances = (self.ids != ids).sum(1) + (self.features != features).sum((1, 2))
            y = self.targets[distances.argmin()]
            scores = torch.zeros(1, len(learn.INTENTS))
            pointers = torch.zeros(1, learn.WIDTH, len(learn.ROLES))
            if ids[0, y[1:]].eq(learn.PAD).any():
                scores[0, learn.INTENTS.index("decline")] = 1
                return scores, pointers
            scores[0, y[0]] = 1
            pointers[0, y[1:], range(len(learn.ROLES))] = 1
            return scores, pointers

    return Retrieval()
