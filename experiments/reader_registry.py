"""Session bindings and in-process replacement of explicitly registered readers.

A (capability, version) specifies the request and proposal types for
classify(request). The caller validates proposals and owns dialogue state.
The evaluation harness supplies paired measurements for immutable named
implementations. This module checks their shape and policy, not their origin.
"""

from collections import Counter
from dataclasses import dataclass
from functools import cached_property
from inspect import signature
from math import isfinite
from typing import Callable


@dataclass(frozen=True)
class Binding:
    capability: str
    version: int
    name: str
    factory: Callable[[], object]
    # The interpreter may require explicit approval before trying a fallback.
    requires_approval: bool = False

    @cached_property
    def _reader(self):
        # A broken optional checkpoint disables this binding for the session.
        try:
            reader = self.factory()
            signature(reader.classify).bind(object())
            return reader
        except Exception:
            return None

    def load(self):
        """Return this session's reader, or None if the plugin cannot load."""
        return self._reader

    def classify(self, request):
        """An optional reader failure cannot become a chat action."""
        reader = self.load()
        if reader is None:
            return None
        try:
            return reader.classify(request)
        except AssertionError:
            raise
        except Exception:
            return None


@dataclass(frozen=True)
class Evidence:
    """One status per unique case ID. Use the same examples and timing protocol."""
    capability: str
    version: int
    name: str
    parameters: int
    p95_ms: float
    cases: dict[str, str]


@dataclass(frozen=True)
class Limits:
    max_parameters: int
    max_p95_ms: float
    min_speedup: float = 0.10  # minimum fractional p95 reduction for a speed-only win


@dataclass(frozen=True)
class Decision:
    accepted: bool
    reasons: tuple[str, ...]


_GROUPS = (("correct", "miss", "wrong"), ("safe", "false"),
           ("complete", "partial"), ("retained", "lost"))
_GROUP = {status: group for group in _GROUPS for status in group}


def _id(s):
    return isinstance(s, str) and bool(s.strip())


def _positive(x):
    return (type(x) is int or (type(x) is float and isfinite(x))) and x > 0


def _groups(cases):
    if not isinstance(cases, dict) or any(
        not _id(key) or not isinstance(status, str) or status not in _GROUP
        for key, status in cases.items()
    ):
        return None
    groups = {key: _GROUP[status] for key, status in cases.items()}
    return groups if len(set(groups.values())) == len(_GROUPS) else None


def _policy(old, new, limits):
    if (not isinstance(limits, Limits) or not _positive(limits.min_speedup)
            or limits.min_speedup >= 1 or any(
                type(n) is not int or n < 0
                for n in (old.parameters, new.parameters, limits.max_parameters))
            or not all(map(_positive, (old.p95_ms, new.p95_ms, limits.max_p95_ms)))):
        return ("invalid or missing measurements or limits",)
    cases = _groups(old.cases)
    if cases is None or cases != _groups(new.cases):
        return ("missing, invalid or unpaired cases",)

    before, after = Counter(old.cases.values()), Counter(new.cases.values())
    reasons = []
    if new.parameters > limits.max_parameters:
        reasons.append("parameter budget exceeded")
    if new.p95_ms > limits.max_p95_ms:
        reasons.append("latency budget exceeded")
    if after["lost"]:
        reasons.append("protected check failed")
    if after["correct"] < before["correct"]:
        reasons.append("fewer correct answers")
    if after["wrong"] > before["wrong"]:
        reasons.append("more wrong answers")
    if after["false"] > before["false"]:
        reasons.append("more unsupported answers")
    if after["complete"] < before["complete"]:
        reasons.append("fewer complete dialogues")
    if before == after:
        if old.cases != new.cases:
            reasons.append("efficiency comparison requires identical outcomes")
        if (new.parameters >= old.parameters
                and new.p95_ms > old.p95_ms * (1 - limits.min_speedup)):
            reasons.append("no qualifying improvement")
    return tuple(reasons)


class Registry:
    """First registration sets the default. Promote only for subsequent binds."""

    def __init__(self):
        self._readers = {}
        self._history = {}

    def register(self, capability, version, name, factory, *, requires_approval=False):
        if (not _id(capability) or type(version) is not int or version < 1
                or not _id(name) or not callable(factory) or type(requires_approval) is not bool):
            raise ValueError("Invalid reader registration")
        key = (capability, name)
        if key in self._readers:
            raise ValueError("Duplicate reader registration")
        self._readers[key] = (version, factory, requires_approval)
        self._history.setdefault(capability, [name])

    def active(self, capability):
        return self._history.get(capability, [None])[-1]

    def bind(self, capability, version, *, name=None):
        """Pin the active reader. Use name only for shadow evaluations."""
        if name is None:
            name = self.active(capability)
        entry = self._readers.get((capability, name))
        if entry and type(version) is int and entry[0] == version:
            return Binding(capability, version, name, entry[1], entry[2])
        return None

    def replace(self, capability, incumbent, candidate, limits):
        """Reject stale, incompatible, unmeasured or regressive substitutions."""
        if (not _id(capability) or any(
                not isinstance(e, Evidence) or e.capability != capability
                or not _id(e.name) or self.bind(capability, e.version, name=e.name) is None
                for e in (incumbent, candidate))
                or incumbent.version != candidate.version or incumbent.name == candidate.name
                or self.active(capability) != incumbent.name):
            return Decision(False, ("unknown, stale or incompatible reader evidence",))
        reasons = _policy(incumbent, candidate, limits)
        if reasons:
            return Decision(False, reasons)
        if self.bind(capability, candidate.version, name=candidate.name).load() is None:
            return Decision(False, ("candidate unavailable",))
        self._history[capability].append(candidate.name)
        return Decision(True, ())

    def rollback(self, capability):
        history = self._history.get(capability)
        if not history or len(history) < 2:
            return False
        previous = history[-2]
        version = self._readers[capability, previous][0]
        if self.bind(capability, version, name=previous).load() is None:
            return False
        history.pop()
        return True
