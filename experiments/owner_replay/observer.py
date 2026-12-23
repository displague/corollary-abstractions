"""A temporary observation history for the existing Chat candidate slot."""
from dataclasses import dataclass, replace
import re

from experiments.owner_choice import learn
from . import inventory, observer_model as model


@dataclass(frozen=True)
class Event:
    index: int
    text: str
    kind: str
    act: str | None
    count: int
    owner: str | None
    observer: str | None
    listener: str | None
    box: str | None
    content: frozenset[str]
    # Each element is a forwarded occurrence, not just matching words.
    evidence: tuple[tuple[int, str], ...]

    @property
    def supported(self):
        return self.act in ("assert", "edit")


def digits(tokens, text):
    values = [t for t in tokens if t.isdecimal()]
    if (len(values) != 1 or len(values[0]) > 12
            or re.search(r"[-−+]\s*\d|[.,]\d|\d\s*[/⁄]|[^\W\d]\d", text)):
        return None
    return int(values[0])


class Candidate:
    fallback_only = True
    variants = ("linked", "displaced", "overlap", "accept", "sparse")

    def __init__(self, panel, sparse, variant="linked"):
        if variant not in self.variants:
            raise ValueError("Unknown observer comparison")
        self.panel = panel
        self.sparse = sparse
        self.variant = variant
        self.reset()

    def reset(self):
        self.lines = ()
        self.index = 0
        self.last = self.pending = self.heard = self.addresses = None
        self.selected = ()

    def content(self, tokens):
        return frozenset(t.casefold() for t in tokens
                         if t.isalpha() and self.sparse.frequency[t.casefold()] <= 1)

    def reply(self, text):
        self.last = self.heard = self.addresses = None
        self.selected = ()
        self.index += 1
        tokens = learn.tokenize(text)
        if not 0 < len(tokens) < learn.WIDTH:
            return self.advance(None)
        kind, sparse_act = self.sparse.scores(tokens)
        if not any(t.isdecimal() for t in tokens):
            if self.lines and kind in ("ask_now", "ask_limit"):
                return self.answer(tokens, kind[4:])
            return self.advance(None)
        value = digits(tokens, text)
        if value is None:
            return self.advance(None)
        reading = self.panel(tokens)
        self.addresses = reading
        act = reading.act
        if self.variant == "sparse":
            act = sparse_act
        elif self.variant == "accept" and act != "edit":
            act = "assert"
        if kind not in ("limit", "now") and act != "edit":
            return self.advance(None)
        roles = {role: reading.resolve(tokens, role) for role in model.fit.ROLES}
        event = Event(self.index, text, kind, act, value, **roles,
                      content=self.content(tokens), evidence=((self.index, text),))
        self.heard = event
        if act == "edit":
            return self.correct(event, tokens, reading.owner)
        self.advance(event)
        if event.supported and event.owner:
            what = "the limit" if kind == "limit" else "the current count"
            return f"I read {value} as {what}.", f"I used your observation “{text}”"
        return None

    def advance(self, entry):
        self.lines = (*self.lines, entry)[-7:]

    def correct(self, event, tokens, address):
        facts = [f for f in self.lines[-6:] if f]
        words = {t.casefold() for t in tokens if t.isalpha()}
        if address and event.owner:
            named = [f for f in facts if f.owner == event.owner and f.supported]
        elif address == 0 and not any(f.owner in words for f in facts):
            named = facts[-1:]
        else:
            named = []
        return self.replace_fact(event, named)

    def replace_fact(self, event, named):
        if (len(named) != 1 or not named[0].supported or not named[0].owner
                or len(named[0].evidence) >= 7):
            self.advance(None)
            return None
        prior = named[0]
        if prior.count == event.count:
            self.advance(None)
            return None
        revised = replace(prior, index=event.index, count=event.count,
                          act="edit", evidence=prior.evidence+event.evidence)
        self.lines = tuple(None if f is prior else f for f in self.lines)
        self.advance(revised)
        self.selected = (revised,)
        return (f"I took that as a change from {prior.count} to {revised.count}.",
                self.basis((revised,)))

    @staticmethod
    def basis(rows):
        return " ".join(f"“{s}”" for row in rows for _, s in row.evidence)

    def answer(self, tokens, kind):
        rows = [f for f in self.lines if f and f.kind == kind]
        if not rows:
            return None
        query = self.content(tokens)
        if self.variant == "overlap":
            required = query & frozenset().union(*(f.content for f in rows))
            matches = [f for f in rows if len(required) >= 2 and required <= f.content]
        else:
            if self.variant == "displaced" and len(rows) > 1:
                rows = [replace(f, owner=n.owner) for f, n in zip(rows, rows[1:]+rows[:1], strict=True)]
            words = {t.casefold() for t in tokens if t.isalpha()}
            owners = {f.owner for f in rows if f.owner in words}
            if len(owners) != 1:
                return None
            owner, = owners
            matches = [f for f in rows if f.owner == owner and f.box and
                       f.box in words - {owner, f.observer, f.listener}]
        if not matches:
            return None
        accepted = tuple(f for f in matches if f.supported)
        label = "limit" if kind == "limit" else "current count"
        if not accepted:
            action = "missing"
            answer = f"I don't have a confirmed {label}."
            evidence = tuple(matches)
        elif len({f.count for f in accepted}) > 1:
            action = "conflict"
            answer = f"I have conflicting values for the {label}. Which one should I use?"
            evidence = accepted
        else:
            action = accepted[-1].count
            answer = f"The {label} is {action}."
            evidence = accepted[-1:]
        self.selected = evidence
        sources = tuple(s for row in evidence for _, s in row.evidence)
        self.last = inventory.Proposal(action, kind, answer, self.basis(evidence), sources)
        return self.last.text, self.last.basis
