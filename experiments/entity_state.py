"""Local equality links for a single episode. No learned vocabulary or device access."""

from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Reference:
    scope: object
    slot: int


@dataclass(frozen=True)
class Event:
    kind: str
    ref: Reference
    value: Fraction | None


def without(changes, ref):
    """The entire symbolic decision. Names and observation indices are unavailable."""
    if ref not in changes:
        raise ValueError("unresolved or inactive reference")
    return {key: value for key, value in changes.items() if key != ref}


class Episode:
    def __init__(self, slots=()):
        slots = tuple(slots)
        if sorted(slots) != list(range(len(slots))):
            raise ValueError("slots must be a permutation")
        self._slots = slots
        self._scope = object()
        self._names = {}
        self._events = []
        self._changes = {}

    @property
    def history(self):
        return tuple(self._events)

    @property
    def changes(self):
        return self._changes.copy()

    @property
    def named(self):
        return {name: self._changes[ref] for name, ref in self._names.items()
                if ref in self._changes}

    def resolve(self, name):
        """Only an earlier observation or assignment can introduce a referent."""
        return self._names.get(name)

    def _mention(self, name):
        if name not in self._names:
            i = len(self._names)
            self._names[name] = Reference(self._scope, self._slots[i] if i < len(self._slots) else i)
        return self._names[name]

    def observe(self, calibration, sample):
        """The supplied calibration applies only to this frame. None marks an unused port."""
        frame = list(zip(calibration, sample, strict=True))
        named = [(name, value) for name, value in frame if name is not None]
        if len({name for name, _ in named}) != len(named):
            raise ValueError("two channels claim the same entity")
        for name, value in named:
            self._events.append(Event("observe", self._mention(name), value))

    def accept(self, named):
        """Record the difference from the previous accepted plan. Keep past IDs."""
        current = {self._mention(k): v for k, v in named.items()}
        for ref in self._changes:
            if ref not in current:
                self._events.append(Event("withdraw", ref, None))
        for ref, value in current.items():
            if self._changes.get(ref) != value:
                self._events.append(Event("assign", ref, value))
        self._changes = current

    def preview_withdrawal(self, ref):
        kept = without(self._changes, ref)
        return {name: kept[key] for name, key in self._names.items() if key in kept}
