"""A ratio can be observed before its input is known. No English reader here."""

from dataclasses import dataclass
from fractions import Fraction
import re

from quantity_literals import parse


@dataclass(frozen=True, order=True)
class Address:
    turn: int
    position: int

    def __post_init__(self):
        if (type(self.turn) is not int or type(self.position) is not int
                or self.turn < 1 or self.position < 0):
            raise ValueError("Invalid literal address")


@dataclass(frozen=True)
class Assertion:
    owner: str
    amount: Address
    output: Address
    divisor: Address
    value: Fraction


@dataclass(frozen=True)
class Relation:
    """The caller identifies asserted observations, their roles and any replacements."""

    rates: tuple[tuple[Address, Address], ...]
    observations: tuple[tuple[str, Address], ...]

    def __post_init__(self):
        if not self.rates or any(out == div for out, div in self.rates):
            raise ValueError("Missing or degenerate rate")
        revisions = [max(out.turn, div.turn) for out, div in self.rates]
        if revisions != sorted(set(revisions)):
            raise ValueError("Ambiguous rate revision")
        if any(not name or not addr.position for name, addr in self.observations):
            raise ValueError("Invalid observation")
        places = [a for _, a in self.observations]
        if places != sorted(set(places)) or set(places).intersection(a for r in self.rates for a in r):
            raise ValueError("Reused or out-of-order observation")

    def bind(self, messages, spans):
        """Resolve every referenced position before using any from that turn.

        Position zero is reserved for an explicitly supplied per-one basis.
        A missing final position could indicate an earlier dropped numeral.
        """
        if len(spans) != len(messages):
            raise ValueError("Missing independent literal spans")
        refs = {a for rate in self.rates for a in rate} | {a for _, a in self.observations}
        values = {}
        for turn in {a.turn for a in refs}:
            if turn >= len(messages):
                raise ValueError("Evidence must precede the question")
            message = messages[turn-1]
            text = parse(message)
            current = [a for a in refs if a.turn == turn]
            if text is None or any(a.position > len(text.values) for a in current):
                return None
            # Compare actual character positions with independent source
            # spans. A dropped number can move every subsequent address.
            tokens = list(re.finditer(r"\d+|[^\W\d_]+", message))
            if len(tokens) != len(text.words):
                return None
            parsed = [tokens[p].span() for p in text.positions]
            if parsed != [tuple(pair) for pair in spans[turn-1]]:
                return None
            for a in current:
                values[a] = text.values[a.position-1] if a.position else 1
        return values

    def answer(self, target, messages, spans):
        amount = dict(self.observations).get(target)
        if amount is None:
            return None
        values = self.bind(messages, spans)
        out, div = self.rates[-1]
        if values is None or values[div] <= 0:
            return None
        value = Fraction(values[amount]*values[out], values[div])
        return Assertion(target, amount, out, div, value)

    def verifies(self, target, messages, spans, claim):
        """Check the question's evidence addresses as well as the cross product."""
        if (target != claim.owner or (claim.output, claim.divisor) != self.rates[-1]
                or dict(self.observations).get(target) != claim.amount):
            return False
        values = self.bind(messages, spans)
        return (values is not None and values[claim.divisor] > 0
                and claim.value * values[claim.divisor] == values[claim.amount] * values[claim.output])
