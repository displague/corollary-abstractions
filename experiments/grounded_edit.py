"""ADR 0152. A failed share revision may have a verified whole-problem alternative."""

from copy import copy

import people_chat
from quantity_literals import parse


def alternative(session, problem, raw):
    """Retain only an agreed edit with an explicit unique old value and a matching unit."""
    text = parse(raw)
    if not text or len(text.values) != 2 or session.problem is not problem:
        return None
    if not session._models() or len(session.models) != 3 or len(session.links) != 3:
        return None
    prior = problem.text
    if session.native is not None:
        reading, _ = session.native.consensus(text, prior)
    else:
        from quantity_reader import consensus
        reading, _ = consensus(session.models, text, prior)
    if reading[0] != "edit":
        return None
    _, slot, index = reading
    if slot not in problem.program[1:] or slot < 0 or index not in (0, 1):
        return None
    old = prior.values[slot]
    new = text.values[index]
    if (old != text.values[1-index] or old == new or prior.values.count(old) != 1
            or not prior.unit(slot) or prior.unit(slot) != text.unit(index)
            or (slot == problem.program[3] and not new)):
        return None
    # Execute the released guards (including every link vote) on a scratch
    # session. Reader weights are shared. Only the immutable Problem may commit.
    scratch = copy(session)
    answer = scratch.reply(raw, compare=False, local=False, history=(), context=())
    expected = problem.edited(slot, new)
    if not answer or scratch.problem != expected:
        return None
    return expected, answer


class Problems(people_chat.Problems):
    def apply(self, problem, raw, seq, read):
        if (read.action in ("revise", "unclear") and not self.shares
                and self.focus is None and self.original.share is None):
            result = alternative(self.original, problem, raw)
            if result is not None:
                self.original.problem, answer = result
                self.session.path["word"] = "changed"
                return answer
        return super().apply(problem, raw, seq, read)


class Trial(people_chat.Trial):
    def _clear(self):
        super()._clear()
        self.problems = Problems(self.problems.original, self)
