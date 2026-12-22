"""Typed interface for proposing an action and word addresses in one utterance."""

from dataclasses import dataclass
import re

from concepts import LIMIT, tokenize
from external_rates import NUMBERS, UNSUPPORTED

NUMERALS = dict(NUMBERS, zero=0)
UNREADABLE = UNSUPPORTED - {"zero"}
COMPARISONS = ("eq", "lt", "le", "gt", "ge")
CONDITIONS = ("full", "empty", "partial", "not_full", *COMPARISONS)
ACTIONS = ("pass", "define", "observe", "ask", *CONDITIONS)


@dataclass(frozen=True)
class Parse:
    action: str
    source: int = -1
    target: int = -1
    number: int = -1
    unit: int = -1


@dataclass(frozen=True)
class Utterance:
    tokens: tuple[str, ...]
    quantities: tuple[tuple[int, int], ...]


def read(text, *, ordinals=()):
    if (len(text) > 600 or re.search(
            r"[^a-z0-9 ,'.?!:;’“”\x22]|[0-9][a-z]|[a-z][0-9]|\.\d|\d,\d{3}\b", text, re.I)):
        return None
    tokens = tokenize(text)
    if not tokens or len(tokens) > LIMIT or UNREADABLE.intersection(tokens).difference(ordinals):
        return None
    quantities = tuple((i, int(t) if t.isdecimal() else NUMERALS[t])
                       for i, t in enumerate(tokens) if t.isdecimal() or t in NUMERALS)
    if any(n > 100_000_000 for _, n in quantities):
        return None
    return Utterance(tokens, quantities)
