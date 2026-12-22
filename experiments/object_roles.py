"""The interpreter validates learned role addresses before changing a record."""

from dataclasses import dataclass

from concepts import Proposal
from rate_scenario import _ORDINALS
from relation_types import NUMERALS, UNREADABLE, Utterance, read

ACTIONS = ("pass", "define", "list", "indexed")
POSITIONS = tuple(map(str, range(1, 7)))
ORDINALS = {w: i for w, i in _ORDINALS.items() if i <= len(POSITIONS)}
TAGS = ("none", "name", "capacity", "unit", "count", "value", *POSITIONS)


@dataclass(frozen=True)
class Reading:
    action: str
    roles: tuple[str, ...]


@dataclass(frozen=True)
class Report(Utterance):
    item: str
    unit: str


def read_turn(text):
    return read(text, ordinals=ORDINALS)


class Complete:
    """Decline an inventory with more unit mentions than assigned amounts."""
    def __init__(self, reader):
        self.reader = reader

    def classify(self, turn):
        reading = self.reader.classify(turn)
        if (isinstance(turn, Report) and isinstance(reading, Reading)
                and reading.action in ("list", "indexed")):
            units = sum(t in (turn.unit, turn.unit[:-1]) for t in turn.tokens)
            assigned = sum(t in POSITIONS or t == "value" for t in reading.roles)
            if units > assigned:
                return Reading("incomplete", ())
        return reading


def register(registry, results, *, default="checked"):
    def factory(arm):
        if arm == "focus":
            from focus_reader import reader
            return reader(results)
        if arm in ("limits-bag", "limits-ordered"):
            from limit_reader import reader
            return reader(results, arm.removeprefix("limits-"))
        if arm in ("intro", "intro-majority", "intro-pool", "intro-replay", "intro-replay-majority"):
            from intro_reader import reader
            return reader(results, "pooled" if arm == "intro-pool" else "ordered",
                          unanimous=not arm.endswith("-majority"), replay=arm.startswith("intro-replay"))
        if arm in ("guarded", "checked"):
            from object_veto import Guarded
            model = Guarded(results / "object-readers")
            return Complete(model) if arm == "checked" else model
        from object_reader import Panel
        return Panel(results / "object-readers", arm)
    names = ("joint", "bound", "scope", "guarded", "checked", "intro", "intro-majority",
             "intro-pool", "intro-replay", "intro-replay-majority", "limits-bag", "limits-ordered", "focus")
    if default not in names:
        raise ValueError("Unknown object reader")
    for arm in sorted(names, key=lambda a: a != default):
        registry.register("objects", 1, arm, lambda arm=arm: factory(arm),
                          requires_approval=arm in ("limits-bag", "limits-ordered", "focus"))


def _positions(turn, proposal):
    if (not isinstance(turn, Utterance) or not isinstance(proposal, Reading)
            or not isinstance(proposal.roles, tuple)
            or len(turn.tokens) != len(proposal.roles)):
        return None
    found = {k: [] for k in TAGS}
    numbers = dict(turn.quantities)
    for i, (word, tag) in enumerate(zip(turn.tokens, proposal.roles, strict=True)):
        if tag not in TAGS:
            return None
        if tag in ("name", "unit"):
            if not word.isalpha() or len(word) > 48 or word in NUMERALS:
                return None
        elif tag == "none":
            if i in numbers and word != "one":
                return None
        elif i not in numbers:
            return None
        found[tag].append(i)
    return found if len(found["name"]) == 1 and found["unit"] else None


def definition(turn, proposal):
    roles = _positions(turn, proposal)
    if (not roles or proposal.action != "define" or len(roles["unit"]) != 1
            or len(roles["capacity"]) != 1 or UNREADABLE.intersection(turn.tokens)
            or any(roles[tag] for tag in ("count", "value", *POSITIONS))):
        return None
    a, b, n = roles["name"][0], roles["unit"][0], roles["capacity"][0]
    name, unit = turn.tokens[a], turn.tokens[b]
    if not unit.endswith("s") or unit in (name, name+"s") or not dict(turn.quantities)[n]:
        return None
    return Proposal("define", a, b, n)


def inventory(turn, proposal, record):
    """Return quantities in object order. Reject partial, duplicate and invalid assignments."""
    roles = _positions(turn, proposal)
    if (not roles or roles["capacity"] or len(roles["count"]) > 1
            or turn.tokens[roles["name"][0]] != record.name+"s"
            or any(turn.tokens[i] not in (record.unit, record.unit[:-1]) for i in roles["unit"])):
        return None
    indexed = [tag for tag in POSITIONS if roles[tag]]
    if proposal.action == "indexed" and not roles["value"]:
        if indexed != list(POSITIONS[:len(indexed)]) or any(len(roles[k]) != 1 for k in indexed):
            return None
        explicit = [ORDINALS[t] for t in turn.tokens if t in ORDINALS]
        if len(set(explicit)) != len(explicit) or any(i > len(indexed) for i in explicit):
            return None
        order = [roles[tag][0] for tag in indexed]
    elif (proposal.action == "list" and not indexed
          and not any(t in ORDINALS for t in turn.tokens)):
        order = roles["value"]
    else:
        return None
    numbers = dict(turn.quantities)
    if (not 2 <= len(order) <= 16 or any(numbers[i] > record.capacity for i in order)
            or any(numbers[i] != len(order) for i in roles["count"])):
        return None
    return tuple(numbers[i] for i in order)
