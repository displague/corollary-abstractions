"""ADR 0158. Immutable proposals, disputed premises and occurrence checks."""
from dataclasses import dataclass, replace
from hashlib import sha256

from deferred_reader import WORD
from deferred_state import Frame
from external_rates import NUMBERS


def named(line):
    return frozenset("name:"+word for word in line.names)


def supported(owner, names):
    # An explicit name is a competing identity. Don't silently infer a pronoun.
    return owner in names if names else owner in {"assistant", "group", "user"}


def matches(raw, quantity, observation):
    """Check the exact occurrence against source text, independently of the role scores."""
    words = list(WORD.finditer(raw))
    indices = [i for i, m in enumerate(words) if m[0].isdecimal() or m[0].casefold() in NUMBERS]
    pos = quantity.address.position-1
    if pos not in range(len(indices)):
        return False
    start = indices[pos]
    stop = indices[pos+1] if pos+1 < len(indices) else len(words)
    unit = quantity.unit_index
    if not start < unit < stop or observation and unit != start+1:
        return False
    literal = words[start][0].casefold()
    value = int(literal) if literal.isdecimal() and len(literal) <= 8 else NUMBERS.get(literal)
    return (value == quantity.value and words[start].span() == quantity.span
            and words[unit][0].casefold() == quantity.unit)


@dataclass(frozen=True)
class Record(Frame):
    # Sources contain accepted writes only. No user text enters the evaluation trace.
    sources: tuple = ()           # (turn, raw, owner at each literal)
    rate_issue: int | None = None
    issues: tuple = ()            # (owner, unresolved message)
    proof: tuple = ()

    def dispute(self, turn, words, names, *, rate=False):
        known = set(self.units).intersection(words)
        prior = dict(self.observations)
        if rate or len(known) == 2:
            return replace(self, rate_issue=turn, proof=())
        pending = dict(self.issues)
        # A named challenge need not disable the independent amounts of others.
        affected = names or {k for k, q in prior.items() if not known or q.unit in known}
        if not names and not affected and prior:
            return replace(self, rate_issue=turn, proof=())
        pending.update((owner, turn) for owner in affected)
        return replace(self, issues=tuple(sorted(pending.items())), proof=())

    def proposed(self, line, read, turn):
        if (not read.links or tuple(n for n, _ in read.links) != line.numbers
                or type(turn) is not int or turn <= max([self.rate_issue or 0,
                                                         *dict(self.issues).values()])):
            return None
        owners = tuple(k for _, k in read.links)
        pending = dict(self.issues)
        rate = read.kind in ("pair", "replace_pair")
        if rate:
            if self.rate_issue and read.kind == "pair":
                read = replace(read, kind="replace_pair")
        else:
            if read.kind not in ("hold", "revise") or not all(
                    supported(k, named(line)) for k in owners):
                return None
            prior = dict(self.observations)
            # A restatement can resolve an earlier disputed observation even
            # when that observation never qualified for a first write.
            if all(k in pending for k in owners):
                if all(k in prior for k in owners):
                    read = replace(read, kind="revise")
                elif not any(k in prior for k in owners):
                    read = replace(read, kind="hold")
        next_frame = super().proposed(line, read, turn)
        if next_frame is None:
            return None
        amounts = self.observations
        issue = self.rate_issue
        if rate:
            for q in next_frame.terms:
                if not matches(line.raw, q, False):
                    return None
            issue = None
        else:
            for (owner, q), n in zip(next_frame.observations[len(amounts):], line.numbers, strict=True):
                q = replace(q, unit_index=n.index+1)
                if not matches(line.raw, q, True):
                    return None
                amounts += ((owner, q),)
                pending.pop(owner, None)
        return Record(next_frame.history, amounts, self.sources+((turn, line.raw, owners),),
                      issue, tuple(sorted(pending.items())))

    def verifies(self, target, wanted, claim):
        if self.rate_issue or target in dict(self.issues) or not super().verifies(target, wanted, claim):
            return False
        by_turn = {turn: (raw, roles) for turn, raw, roles in self.sources}
        amount = dict(self.observations)[target]
        for q, role in ((amount, target), *((q, "term") for q in self.terms)):
            raw, roles = by_turn.get(q.address.turn, ("", ()))
            pos = q.address.position-1
            if (pos not in range(len(roles)) or roles[pos] != role or
                    not matches(raw, q, role != "term")):
                return False
        return True

    def trace(self):
        return dict(super().trace(), disputed_rate=self.rate_issue, disputed_amounts=self.issues,
                    proof=self.proof, sources=[(turn, sha256(raw.encode()).hexdigest(), roles)
                                               for turn, raw, roles in self.sources])
