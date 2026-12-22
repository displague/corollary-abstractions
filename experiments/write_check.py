"""Ask frozen definition readers to confirm an individual write proposal."""

from focus_reader import Focus
from limit_reader import KINDS
from owned import Reading


def eligible(p):
    return (type(p) is Reading and p.source == "direct" and p.scope == "individual"
            and p.act in ("assert", "correct"))


def votes(turn, voters):
    kinds = []
    for model in voters:
        try:
            v = model.predict(turn)
        except AssertionError:
            raise
        except Exception:
            return None
        kind = v.kind if type(v) is Focus else v
        if type(kind) is not str or kind not in KINDS:
            return None
        kinds.append(kind)
    return kinds


def approved(kinds):
    return kinds is not None and 2*kinds.count("capacity") > len(kinds)


class WriteCheck:
    """The only intervention is abstaining on an otherwise proposed write."""

    def __init__(self, owner, voters, *, mode="both"):
        if mode not in ("both", "assertions", "observations"):
            raise ValueError("Unknown personal write policy")
        self.mode = mode
        self.owner = owner
        self.voters = tuple(voters)

    def classify(self, turn):
        proposal = self.owner.classify(turn)
        if not eligible(proposal) or (self.mode != "both" and proposal.act == "correct"):
            return proposal
        kinds = votes(turn, self.voters)
        if self.mode == "observations":
            if kinds and 2*kinds.count("observed") <= len(kinds):
                return proposal
        elif approved(kinds):
            return proposal
        return None
