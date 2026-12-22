"""Experimental choices on a speaker abstention. No authority over report disposition."""

from owned import ReportReading, Speaker, _addressed


class Policy:
    def __init__(self, mode, owner, pointer):
        if mode not in ("other", "recorded", "open", "supported"):
            raise ValueError("Unknown speaker policy")
        self.mode, self.owner, self.pointer = mode, owner, pointer

    def classify(self, x):
        if self.mode in ("open", "supported"):
            vote = self.pointer.classify(x)
            if vote is not None:
                # Never convert a malformed vote into authority to fall back.
                if type(vote) is Speaker and type(vote.index) is int and 0 <= vote.index < len(x.turn.tokens):
                    return vote
                return None
        # The host already validated the original report. Obtain the same
        # reading on the substituted tokens without changing the binding API.
        p = self.owner.classify(x.turn)
        if not isinstance(p, ReportReading) or not _addressed(x.turn, p, ""):
            return None
        tokens = x.turn.tokens
        if self.mode == "other":
            candidates = [i for i, w in enumerate(tokens)
                          if i not in (p.owner, p.name, p.unit, p.number)
                          and w != tokens[p.owner] and w in x.people and tokens.count(w) == 1]
            return Speaker(candidates[0]) if len(candidates) == 1 else None
        if self.mode == "open" or tokens[p.speaker] in x.people:
            return Speaker(p.speaker)
        return None
