"""Immutable, source-addressed proportional evidence. No language classification here."""
from dataclasses import dataclass
from fractions import Fraction

from external_rates import Rate
from rate_relation import Address, Assertion


@dataclass(frozen=True)
class Quantity:
    address: Address
    value: int
    span: tuple[int, int]
    unit: str
    unit_index: int


@dataclass(frozen=True)
class Frame:
    history: tuple = ()  # one pair of literal quantities per version
    observations: tuple = ()  # (owner, quantity) in evidence order

    @property
    def terms(self):
        return self.history[-1] if self.history else ()

    @property
    def units(self):
        return tuple(term.unit for term in self.terms)

    def trace(self):
        def pos(q):
            return (q.address.turn, q.address.position, q.span, q.value, q.unit, q.unit_index)

        return dict(rates=[[pos(term) for term in pair] for pair in self.history],
                    amounts=[(owner, pos(q)) for owner, q in self.observations])

    def proposed(self, line, read, turn):
        """A single unbound pointer invalidates all writes in the message."""
        def resolve(literal, i):
            if (literal not in line.numbers or i not in range(len(line.words))
                    or not line.words[i].isalpha() or line.tokens[i] == "<num>"):
                raise ValueError("Invalid evidence pointer")
            address = Address(turn, line.numbers.index(literal)+1)
            return Quantity(address, literal.value, literal.span, line.words[i], i)

        if type(turn) is not int or turn < 1 or not read.links:
            return None
        if self.history and (turn <= self.terms[0].address.turn or
                self.observations and turn <= self.observations[-1][1].address.turn):
            return None
        if read.kind in ("pair", "replace_pair"):
            # Both unit heads must attach on the right of their own quantity.
            if (len(read.links) != 2 or len(read.units) != 2
                    or any(k != "term" or n not in line.numbers or n.value <= 0 for n, k in read.links)
                    or not (read.links[0][0].index < read.units[0] < read.links[1][0].index
                            < read.units[1] < len(line.words))):
                return None
            if any(not line.words[i].isalpha() or line.tokens[i] == "<num>" for i in read.units):
                return None
            terms = tuple(resolve(n, i) for (n, _), i in zip(read.links, read.units, strict=True))
            names = {term.unit for term in terms}
            if len(names) != 2:
                return None
            if not self.history:
                return Frame((terms,)) if read.kind == "pair" else None
            if names != set(self.units) or read.kind != "replace_pair":
                return None
            return Frame((*self.history, terms), self.observations)

        if read.kind not in ("hold", "revise") or not self.history:
            return None
        # Share an explicitly repeated unit across parallel clauses only if unique.
        indices = {w: i for i, w in enumerate(line.words) if w in self.units}
        if len(indices) != 1:
            return None
        additions = []
        prior = dict(self.observations)
        for n, owner in read.links:
            if (n not in line.numbers or not owner or owner == "term"
                    or (owner in prior) != (read.kind == "revise")):
                return None
            amount = resolve(n, next(iter(indices.values())))
            if owner in prior and prior[owner].unit != amount.unit:
                return None
            additions.append((owner, amount))
        if (len(set(k for k, _ in additions)) != len(additions)
                or len(set(q.address for _, q in additions)) != len(additions)):
            return None
        return Frame(self.history, self.observations+tuple(additions))

    def answer(self, target, wanted):
        if wanted not in self.units or not target:
            return None
        amount = dict(self.observations).get(target)
        if amount is None or amount.unit not in self.units or amount.unit == wanted:
            return None
        left, right = self.terms
        known = "item" if amount.unit == left.unit else "resource"
        rate = Rate(left.unit, left.value, right.unit, right.value)
        output, basis = (right, left) if known == "item" else (left, right)
        value = amount.value*rate.factor(known)
        claim = Assertion(target, amount.address, output.address, basis.address, value)
        return claim if self.verifies(target, wanted, claim) else None

    def verifies(self, target, wanted, claim):
        """Re-select current terms and observation, then invert using exact arithmetic."""
        if not claim or target != claim.owner or len(self.terms) != 2:
            return False
        amount = next((q for k, q in reversed(self.observations) if k == target), None)
        terms = {q.unit: q for q in self.terms}
        if (not amount or amount.address != claim.amount or amount.unit == wanted
                or amount.unit not in terms or wanted not in terms):
            return False
        out, divisor = terms[wanted], terms[amount.unit]
        return (out.address == claim.output and divisor.address == claim.divisor
                and out.value > 0 and divisor.value > 0 and isinstance(claim.value, Fraction)
                and claim.value*divisor.value == amount.value*out.value)
