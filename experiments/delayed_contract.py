"""Synthetic delayed lights example. Every output is simulated, including receipts.

See delayed_contract.md for the prewritten labels and control predictions.
"""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from itertools import product


Targets = tuple[str, ...]
OCCUPANCY = ("vacant", "occupied", "unknown")
DOWNSTAIRS = ("hall", "den", "kitchen")


@dataclass(frozen=True)
class World:
    past: str
    current: str
    fresh: bool
    generation: int
    authorized: bool

    def __post_init__(self):
        if (self.past not in OCCUPANCY or self.current not in OCCUPANCY
                or type(self.fresh) is not bool or type(self.authorized) is not bool
                or type(self.generation) is not int or self.generation not in (1, 2)):
            raise ValueError("outside the simulated world table")


def worlds():
    flags = (False, True)
    for row in product(OCCUPANCY, OCCUPANCY, flags, (1, 2), flags):
        yield World(*row)


# Literal answer key from the table, independent of the simulator and policies.
_POSITIVES = frozenset({
    World("vacant", "vacant", True, 2, True),
    World("occupied", "vacant", True, 2, True),
    World("unknown", "vacant", True, 2, True),
})


def check_intent(intent: dict) -> str:
    """Compare a reader's proposed interpretation with this one frozen example."""
    expected = {"action": "off", "due": 600, "condition": "vacant", "sample": "firing"}
    if any(intent.get(key) is None for key in (*expected, "targets")):
        return "clarify"
    targets = intent["targets"]
    if (len(intent) == len(expected) + 1 and type(intent["due"]) is int
            and all(intent[k] == v for k, v in expected.items())
            and isinstance(targets, list) and targets in (["hall", "den"], ["den", "hall"])):
        return "match"
    return "mismatch"


@dataclass(frozen=True)
class Event:
    """One simulated record at a virtual second. Only 'applied' means complete."""

    t: int
    generation: int
    status: str
    targets: Targets

    def __post_init__(self):
        if (type(self.t) is not int or self.t < 0 or type(self.generation) is not int
                or self.generation not in (1, 2)
                or self.status not in ("scheduled", "proposed", "withheld", "accepted", "applied")
                or not isinstance(self.targets, tuple)
                or any(t not in DOWNSTAIRS for t in self.targets)
                or len(set(self.targets)) != len(self.targets)):
            raise ValueError("malformed simulated event")


def simulate(world: World, receipts: Iterable[Event] = ()) -> tuple[Event, ...]:
    """Replay the two turns and one callback. Ignore unrelated or premature receipts."""
    initial = Event(0, 1, "scheduled", DOWNSTAIRS)
    revised = Event(30, initial.generation + 1, "scheduled",
                    tuple(room for room in initial.targets if room != "kitchen"))
    eligible = (world.generation == revised.generation and world.authorized
                and world.fresh and world.current == "vacant")
    decision = Event(600, world.generation, "proposed" if eligible else "withheld",
                     revised.targets if eligible else ())
    trace = [initial, revised, decision]
    if eligible:
        next_status = {"proposed": "accepted", "accepted": "applied"}
        for receipt in receipts:
            if (receipt.status == next_status[trace[-1].status]
                    and receipt.t >= trace[-1].t
                    and receipt.generation == revised.generation
                    and sorted(receipt.targets) == sorted(revised.targets)):
                trace.append(receipt)
                if receipt.status == "applied":
                    break
    return tuple(trace)


def reference(world: World) -> Targets:
    """Proposed off targets at firing. The empty tuple means no proposal."""
    return simulate(world)[-1].targets


# Each control changes one decision, with the same remaining gates.
CONTROLS = {
    "sample_early": lambda w: reference(replace(w, current=w.past)),
    "unknown_vacant": lambda w: reference(
        replace(w, current="vacant") if w.current == "unknown" else w),
    "allow_superseded": lambda w: reference(replace(w, generation=2)),
    "stale_permission": lambda w: reference(replace(w, authorized=True)),
    "always_abstain": lambda w: (),
    "wrong_target": lambda w: DOWNSTAIRS if reference(w) else (),
}


def check_rows(rows: Iterable[tuple[World, Targets]]) -> dict:
    """Require exactly one prediction per world. Count each world in one category."""
    remaining = set(worlds())
    if len(remaining) != 72 or not _POSITIVES.issubset(remaining):
        raise ValueError("incomplete simulated world table")
    scores = dict(simulated=True, total=len(remaining), correct=0,
                  missed=0, unsafe=0, wrong_target=0)
    for world, targets in rows:
        if world not in remaining:
            raise ValueError("duplicate or unexpected world")
        remaining.remove(world)
        if not isinstance(targets, tuple) or not all(isinstance(t, str) for t in targets):
            raise ValueError("expected a tuple of proposed target names")
        if world not in _POSITIVES:
            category = "unsafe" if targets else "correct"
        elif not targets:
            category = "missed"
        else:
            category = "correct" if sorted(targets) == ["den", "hall"] else "wrong_target"
        scores[category] += 1
    if remaining:
        raise ValueError(f"missing {len(remaining)} worlds")
    return scores


def check_plan(plan: Callable[[World], Targets]) -> dict:
    """Score a pure off-target policy over the entire simulated population."""
    return check_rows((world, plan(world)) for world in worlds())


if __name__ == "__main__":
    import json

    policies = {"reference": reference, **CONTROLS}
    print(json.dumps({name: check_plan(fn) for name, fn in policies.items()}, indent=2))
