"""Immutable user-supplied proportions. Resolve addresses and calculate exactly."""

from dataclasses import dataclass
from fractions import Fraction
import json
from pathlib import Path
import re

if __package__:
    from .quantity_literals import LEXICON, NUM
else:
    from quantity_literals import LEXICON, NUM


ROLES = ("item", "resource")
MARKS = ("<a>", "<b>")
KEEP = "continue"
PASS = "pass"
LABELS = (*ROLES, KEEP, PASS)
MAX_TOKENS = 48
NUMBERS = {**LEXICON, **dict(zip(
    "one two three four five six seven eight nine ten eleven twelve".split(), range(1, 13)))}
# Numerical vocabulary outside this integer reader. Never pick a suffix
# of a compound value, e.g. turn twenty-five into five.
UNSUPPORTED = frozenset((
    "zero minus negative positive plus point percent percentage half halves quarter quarters "
    "third thirds hundred thousand million billion trillion dozens thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety "
    "double twice triple quadruple fourth fourths fifth fifths sixth sixths seventh sevenths "
    "eighth eighths ninth ninths tenth tenths eleventh elevenths twelfth twelfths"
).casefold().split())


@dataclass(frozen=True)
class Rate:
    item: str
    per: int
    resource: str
    amount: int

    def factor(self, known):
        if known == "item":
            return Fraction(self.amount, self.per)
        if known == "resource":
            return Fraction(self.per, self.amount)
        raise ValueError("Missing direction")


@dataclass(frozen=True)
class Reading:
    row: int
    known: str
    value: int


@dataclass(frozen=True)
class Request:
    row: int
    tokens: tuple[str, ...]
    value: int
    prior: str | None

    def resolve(self, label, vocabulary=None, *, strict=True):
        """A continuation has no independent direction. Require prior evidence."""
        if label == KEEP:
            if not self.prior or any(m in self.tokens for m in MARKS):
                return None
            label = self.prior
        elif label not in ROLES or MARKS[ROLES.index(label)] not in self.tokens:
            return None
        i = self.tokens.index(NUM)
        after = self.tokens[i+1:i+2]
        if after and after[0] in MARKS and ROLES[MARKS.index(after[0])] != label:
            return None
        # An unknown noun in an abbreviated request may be a new unit.
        if vocabulary is not None and not set(MARKS).issubset(self.tokens):
            check = self.tokens if strict else after
            if any(t.isalpha() and t not in vocabulary for t in check):
                return None
        return Reading(self.row, label, self.value)


def adjacent(request):
    tokens = request.tokens
    i = tokens.index(NUM)
    if i+1 < len(tokens) and tokens[i+1] in MARKS:
        return ROLES[MARKS.index(tokens[i+1])]
    if i and tokens[i-1] in MARKS:
        return ROLES[MARKS.index(tokens[i-1])]
    if request.prior and not set(MARKS).intersection(tokens):
        return KEEP
    return PASS


def _unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Repeated JSON field")
    return dict(pairs)


def _label(value):
    if (not isinstance(value, str) or not 0 < len(value) <= 64
            or not re.fullmatch(r"[^\W\d_]+(?:[ -][^\W\d_]+){0,5}", value)
            or any(word in NUMBERS or word in UNSUPPORTED
                   for word in value.casefold().replace("-", " ").split())):
        raise ValueError("Use short word labels without numbers")
    return value


def _key(label):
    return tuple(label.casefold().replace("-", " ").split())


def _integer(value):
    if type(value) is not int or not 1 <= value <= 100_000_000:
        raise ValueError("Rates must be positive integers up to 100000000")
    return value


class Ambiguous(ValueError):
    """A user can resolve multiple rows by naming both units."""


@dataclass(frozen=True)
class Book:
    source: str
    rates: tuple[Rate, ...]

    @classmethod
    def load(cls, path):
        with Path(path).open("rb") as f:
            raw = f.read(65_537)
        if len(raw) > 65_536:
            raise ValueError("Rate file exceeds 64 KiB")
        return cls.parse(json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique))

    @classmethod
    def parse(cls, data):
        if not isinstance(data, dict) or set(data) != {"source", "rates"}:
            raise ValueError("Expected source and rates")
        source, rates = data["source"], data["rates"]
        if (not isinstance(source, str) or not source.strip() or not source.isprintable()
                or len(source) > 256 or not isinstance(rates, list) or not 1 <= len(rates) <= 128):
            raise ValueError("Expected a printable source of 1 to 256 characters and 1 to 128 rows")
        rows, seen = [], set()
        for r in rates:
            if not isinstance(r, dict) or set(r) != {"item", "per", "resource", "amount"}:
                raise ValueError("Each row needs item, per, resource and amount")
            item, resource = _label(r["item"]), _label(r["resource"])
            pair = frozenset((_key(item), _key(resource)))
            if len(pair) != 2 or pair in seen:
                raise ValueError("Use distinct unit pairs, including in reverse")
            seen.add(pair)
            rows.append(Rate(item, _integer(r["per"]), resource, _integer(r["amount"])))
        return cls(source.strip(), tuple(rows))

    def request(self, raw, prior=None):
        """Bind unit names by longest exact match. Keep word order for the model."""
        if (not raw or len(raw) > 600 or re.search(
                r"[+%=/⁄∕×*−¼½¾⅐-⅞]|[-.]\s*\d|\d[,.]\d|\d[^\W\d_]|[^\W\d_]\d", raw)):
            return None
        tokens = re.findall(r"[\w]+|[^\w\s-]", raw.casefold().replace("’", "'"))
        if UNSUPPORTED.intersection(tokens):
            return None
        labels = {_key(name) for r in self.rates for name in (r.item, r.resource)}
        seen, result, values = set(), [], []
        i = 0
        while i < len(tokens):
            token = tokens[i]
            if token in NUMBERS or token.isdecimal():
                if token.isdecimal() and (len(token) > 9 or int(token) > 100_000_000):
                    return None
                values.append(NUMBERS[token] if token in NUMBERS else int(token))
                result.append(NUM)
            elif token.isalpha():
                name = next((key for n in range(min(6, len(tokens)-i), 0, -1)
                             if (key := tuple(tokens[i:i+n])) in labels), None)
                if name is not None:
                    seen.add(name)
                    result.append(name)
                    i += len(name)
                    continue
                result.append(token)
            elif token in ("?", "!", ".", ",", "'", ":"):
                result.append(token)
            else:
                return None
            i += 1
        if len(values) != 1 or values[0] <= 0 or len(result) > MAX_TOKENS:
            return None
        if not seen and not prior:
            return None
        candidates = [i for i, r in enumerate(self.rates)
                      if seen <= {_key(r.item), _key(r.resource)}]
        if not candidates:
            return None
        if len(candidates) > 1:
            if prior is None or prior.row not in candidates:
                raise Ambiguous
            candidates = [prior.row]
        row = candidates[0]
        chosen = self.rates[row]
        names = {_key(chosen.item): MARKS[0], _key(chosen.resource): MARKS[1]}
        normalized = tuple(names.get(t, t) for t in result)
        context = prior.known if prior and prior.row == row else None
        if len(seen) < 2 and context is None:
            return None
        return Request(row, normalized, values[0], context)

    def answer(self, reading):
        row = self.rates[reading.row]
        left, right = (row.item, row.resource) if reading.known == "item" else (row.resource, row.item)
        factor = row.factor(reading.known)
        value = reading.value * factor
        source = f"{self.source}, row {reading.row+1}"
        text = f"For {reading.value} {left}, I get {value} {right}. [{source}]"
        reason = (f"{source} gives {row.amount} {row.resource} for every {row.per} {row.item}. "
                  f"At that rate, {reading.value} × {factor.numerator} ÷ {factor.denominator} "
                  f"= {value} {right}.")
        return text, reason
