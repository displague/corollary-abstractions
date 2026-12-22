"""Session-local conditional categories. No natural-language predicates here."""

from dataclasses import dataclass, replace
import operator

from relation_types import ACTIONS, COMPARISONS, CONDITIONS, NUMERALS, Parse

OPS = {"eq": operator.eq, "lt": operator.lt, "le": operator.le,
       "gt": operator.gt, "ge": operator.ge}
DESCRIPTIONS = {"full": "full", "empty": "empty", "not_full": "below capacity",
                "partial": "neither empty nor full", "eq": "exactly", "lt": "fewer than",
                "le": "at most", "ge": "at least", "gt": "more than"}


@dataclass(frozen=True)
class Rule:
    name: str
    label: str
    op: str
    limit: int | None
    source: str

    def accepts(self, value, capacity):
        if self.op in OPS:
            return OPS[self.op](value, self.limit)
        return {"full": value == capacity, "empty": value == 0, "not_full": value < capacity,
                "partial": 0 < value < capacity}[self.op]

    def explain(self, rec):
        condition = DESCRIPTIONS[self.op]
        if self.limit is None:
            return f"I'll count a {self.name} as a {self.label} when it's {condition}."
        return (f"I'll count a {self.name} as a {self.label} when it holds "
                f"{condition} {self.limit} {rec.unit}.")


@dataclass(frozen=True)
class Inventory:
    values: tuple[int, ...]
    source: str


@dataclass(frozen=True)
class Verdict:
    rule: Rule
    values: tuple[int, ...]
    matches: tuple[int, ...]


def register(registry, results):
    def factory(arm):
        from relation_reader import Panel
        return Panel(results / "grammar-relations", arm)
    for arm in ("ordered", "bag", "transfer"):
        registry.register("relations", 1, arm, lambda arm=arm: factory(arm))


def valid(p, r):
    return (isinstance(p, Parse) and p.action in ACTIONS and p.action != "pass"
            and all(type(i) is int and -1 <= i < len(r.tokens)
                    for i in (p.source, p.target, p.number, p.unit)) and p.source >= 0
            and all(r.tokens[i].isalpha() and r.tokens[i] not in NUMERALS
                    and len(r.tokens[i]) <= 48 for i in (p.source, p.target, p.unit) if i >= 0))


def extract(p, r, text):
    """Copy the proposed addresses. Validate operator arity and distinct terms."""
    if not valid(p, r) or p.action not in CONDITIONS or p.target == -1:
        return None
    name, label = r.tokens[p.source], r.tokens[p.target]
    if name == label or name+"s" == label or label+"s" == name:
        return None
    threshold = dict(r.quantities).get(p.number)
    if p.action in COMPARISONS:
        if threshold is None or len(r.quantities) != 1:
            return None
    elif p.number >= 0 or r.quantities:
        return None
    return Rule(name, label, p.action, threshold, text)


def classify(rec, rule, inventory):
    positions = tuple(i for i, n in enumerate(inventory.values, 1)
                      if rule.accepts(n, rec.capacity))
    return Verdict(rule, inventory.values, positions)


def summary(rec, verdict):
    rule, values, matches = verdict.rule, verdict.values, verdict.matches
    labels = f"{rule.label}s"
    text = f"{len(matches)} of {len(values)} {rec.name}s qualify as {labels}."
    if matches:
        text += " Matching positions: " + ", ".join(map(str, matches)) + "."
    if rule.op == "full":
        missing = [(i, rec.capacity-n) for i, n in enumerate(values, 1) if n < rec.capacity]
        if len(missing) == 1:
            i, n = missing[0]
            text += f" Item {i} needs {n} more {rec.unit}."
    return text


class Relations:
    def __init__(self, binding):
        self.binding = binding
        self.rules = {}
        self.inventory = {}
        self.last = ()
        self.claim = None

    def for_name(self, name):
        return [r for r in self.rules.values() if r.name == name]

    def show(self, rec, rules):
        inventory = self.inventory.get(rec.name)
        if inventory is None and rec.fill is not None and rec.count and rec.count <= 16:
            inventory = Inventory((rec.fill,) * rec.count, rec.fill_source)
        reason = [f'You told me “{rec.source}”'] + [f'Your rule was “{r.source}”' for r in rules]
        if inventory is None:
            return " ".join(r.explain(rec) for r in rules), " ".join(reason)
        self.last = tuple(classify(rec, rule, inventory) for rule in rules)
        reason += [f'You gave “{inventory.source}”',
                   f"Each {rec.name} can hold {rec.capacity} {rec.unit}."]
        for verdict in self.last:
            reason.append(verdict.rule.explain(rec))
            reason.append(", ".join(f"#{i} ({v}) " + ("fits" if i in verdict.matches else "doesn't fit")
                                    for i, v in enumerate(inventory.values, 1)) + ".")
        return " ".join(summary(rec, v) for v in self.last), " ".join(reason)

    def accept(self, records, r, p, text):
        self.last = ()
        if not valid(p, r):
            return None
        noun = r.tokens[p.source]
        if p.action in CONDITIONS:
            rule = extract(p, r, text)
            if not rule or noun not in records:
                return None
            rec = records[noun]
            if p.unit >= 0 and r.tokens[p.unit] != rec.unit:
                return None
            label = rule.label
            if (label in records or label+"s" in records or label == rec.unit
                    or any(label == n+"s" for n in records)
                    or any(label == k+"s" or label+"s" == k for k in self.rules)):
                return None
            if label in self.rules:
                old = self.rules[label]
                if (old.name, old.op, old.limit) != (noun, rule.op, rule.limit):
                    return (f"I already have a different rule for {label}. I kept it unchanged.",
                            old.source)
            elif len(self.rules) >= 32:
                return None
            self.rules[label] = rule
            return self.show(rec, [rule])
        if p.action == "ask" and not r.quantities:
            rules = [rule for key, rule in self.rules.items() if noun in (key, key+"s")]
            if len(rules) == 1 and rules[0].name in records:
                rec = records[rules[0].name]
                response, basis = self.show(rec, rules)
                if self.last:
                    response = rules[0].explain(rec) + " " + response
                return response, basis
        if p.action != "observe" or len(r.quantities) < 2:
            return None
        refs = [n for n in records if n+"s" == noun]
        if len(refs) != 1:
            return None
        rec = records[refs[0]]
        rules = self.for_name(rec.name)
        if not rules or any(n != rec.name and (n in r.tokens or n+"s" in r.tokens) for n in records):
            return None
        if p.target >= 0 and r.tokens[p.target] != rec.unit:
            return None
        values = tuple(n for i, n in r.quantities if i != p.number)
        if p.number >= 0 and dict(r.quantities).get(p.number) != len(values):
            return ("The stated count and the list length disagree. Can you check them?", text)
        if not 2 <= len(values) <= 16:
            return None
        if max(values) > rec.capacity:
            return (f"One of those amounts exceeds {rec.capacity} {rec.unit}. Can you check it?",
                    rec.source)
        return self.record(records, rec, rules, values, text)

    def record(self, records, rec, rules, values, text):
        self.inventory[rec.name] = Inventory(values, text)
        records[rec.name] = replace(rec, count=len(values), count_source=text, fill=None, fill_source="")
        return self.show(records[rec.name], rules)
