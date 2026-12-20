"""Offline point-mass corrections and their counterfactuals. See docs/PAIRED-EPISODES.md."""

from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, replace
from fractions import Fraction
from functools import lru_cache
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import random


ROLES = ("mass", "speed")
CHANNELS = (*ROLES, "null")
UNITS = {"mass": "kg", "speed": "m/s", "null": "1"}
TIMES = (0, 1, 2)
GAINS = (Fraction(1), Fraction(1, 2))
BODIES = {"train": ((1, 2), (2, 3)), "test": ((3, 2), (4, 1))}
PAIRINGS = ("gold", "shuffled", "unrelated")


@dataclass(frozen=True)
class Family:
    name: str
    mass: int
    speed: int
    request: str
    correction: str


# Partition inputs here, before any text, physical states or sensor rows exist.
FAMILIES = {
    "train": (
        Family("cart", 2, 2, "{x} and {y}. How does kinetic energy change?",
               "Wait, cancel the change to {z}."),
        Family("ball", 2, 3, "If I {x} and {y}, what happens to kinetic energy?",
               "Sorry, put the {z} back to its original value."),
        Family("sled", 3, 2, "{x} and {y}. What happens to kinetic energy?",
               "Actually, undo the change to {z}."),
        Family("puck", 4, 4, "Compare kinetic energy before and after I {x} and {y}.",
               "On second thought, keep the original {z}."),
    ),
    "test": (
        Family("wagon", 3, 4, "For a kinetic energy comparison, {x} and {y}.",
               "Leave {z} as it was after all."),
        Family("bead", 4, 3, "How much kinetic energy would it have if we {x} and {y}?",
               "Scratch the part about the {z}."),
    ),
}


@dataclass(frozen=True)
class State:
    """End of a one-second leg, with its delivered force. Frame is the lab."""

    t: int
    mass_kg: int
    speed_m_s: Fraction
    position_m: Fraction
    force_n: Fraction


@dataclass(frozen=True)
class Episode:
    """Audit record. Do not feed the full object or its identifiers to a predictor."""

    episode_id: str
    pair_id: str
    split: str
    family: str
    text: str
    followup: str
    equation: str
    order: tuple[str, str]      # roles in initial mention order
    factors: tuple[int, int]    # initial requests in mention order
    retract: int                # scored index into order
    actions: tuple[tuple[int, int, int], ...]  # second, anonymous channel, factor
    intended: tuple[int, int]   # mass, speed ratios to baseline, always in SI role order
    commanded: tuple[int, int]
    achieved: tuple[float, float]
    intended_energy: int        # energy ratios to baseline
    achieved_energy: float
    mismatch: bool              # speed missed its command
    trajectory: tuple[State, ...]
    channels: tuple[str, str, str]
    trace_order: tuple[int, int]  # sensor column for each mention
    trace: tuple[tuple[float, float, float], ...]
    trace_id: str
    pairing: str = "gold"
    times: tuple[int, ...] = TIMES

    def observations(self, cutoff: int):
        """Only expose calibrated readings up to and including this virtual second."""
        if type(cutoff) is not int or cutoff not in TIMES:
            raise ValueError("cutoff must be 0, 1 or 2")
        return self.trace[:cutoff + 1]


def _rollout(body, channels, actions, gain):
    """Interpret anonymous assignments, then integrate two constant-force legs."""
    mass0, speed0 = body
    state = State(0, mass0, Fraction(speed0), Fraction(0), Fraction(0))
    path = [state]
    factors = dict.fromkeys(ROLES, 1)
    for t in (0, 1):
        for when, index, factor in actions:
            if when == t:
                factors[channels[index]] = factor
        mass = mass0 * factors["mass"]
        goal = speed0 * factors["speed"]
        # Replace mass at the current position and velocity. Duration is one second.
        force = gain * mass * (goal - state.speed_m_s)
        delta = force / mass
        state = State(t + 1, mass, state.speed_m_s + delta,
                      state.position_m + state.speed_m_s + delta / 2, force)
        path.append(state)
    return (factors["mass"], factors["speed"]), tuple(path)


def _sample(state, channels):
    values = {"mass": state.mass_kg, "speed": state.speed_m_s, "null": 1}
    return tuple(float(values[c]) for c in channels)


def _energy(state):
    return state.mass_kg * state.speed_m_s ** 2 / 2


def _request(family, order, factors):
    def phrase(name, amount):
        if family.name == "wagon":
            return f"make the {name} {amount} times its original value"
        return {2: "double", 3: "triple", 4: "quadruple"}[amount] + " the " + name

    x, y = [phrase(n, f) for n, f in zip(order, factors)]
    text = family.request.format(x=x, y=y)
    return text[0].upper() + text[1:]


def _digest(value):
    # Serialize exact state fractions as strings to preserve their denominators.
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return sha256(raw.encode("utf-8")).hexdigest()


def _episode(split, family, order, channels, gain, body, withdrawn):
    # Source labels refer to physical roles, independently of edit execution.
    a, b = family.mass, family.speed
    intended, ratio = {"mass": ((1, b), b*b), "speed": ((a, 1), a)}[withdrawn]
    factors = (a, b) if order == ROLES else (b, a)
    cols = tuple(channels.index(role) for role in order)
    actions = ((0, cols[0], factors[0]), (0, cols[1], factors[1]),
               (1, channels.index(withdrawn), 1))
    command, path = _rollout(body, channels, actions, gain)
    if command != intended:
        raise ValueError("command disagrees with the requested correction")
    start, end = path[0], path[-1]
    achieved = Fraction(end.mass_kg, start.mass_kg), end.speed_m_s / start.speed_m_s
    pair = _digest([split, family.name, body, gain, order, channels])[:16]
    key = _digest([pair, withdrawn])[:16]
    return Episode(
        episode_id=key, pair_id=pair, split=split, family=family.name,
        text=_request(family, order, factors), followup=family.correction.format(z=withdrawn),
        equation=f"K = m*v^2/2, (m,v) -> ({a}m,{b}v) -> ({intended[0]}m,{intended[1]}v)",
        order=order, factors=factors, retract=order.index(withdrawn), actions=actions,
        intended=intended, commanded=command, achieved=tuple(map(float, achieved)),
        intended_energy=ratio, achieved_energy=float(_energy(end) / _energy(start)),
        mismatch=achieved[1] != command[1], trajectory=path, channels=channels,
        trace_order=cols, trace=tuple(_sample(s, channels) for s in path), trace_id=key,
    )


@lru_cache(maxsize=2)
def _groups(split):
    # A block crosses body and withdrawal. Only channel-compatible blocks can donate.
    return {
        (f.name, order, channels, gain): tuple(
            _episode(split, f, order, channels, gain, body, withdrawn)
            for body, withdrawn in product(BODIES[split], ROLES)
        )
        for f, order, channels, gain in product(
            FAMILIES[split], permutations(ROLES), permutations(CHANNELS), GAINS)
    }


# Each permutation is a derangement of the four body x withdrawal combinations.
# Position parity identifies the withdrawn role in a block, independent of order.
_SHUFFLES = tuple(
    perm for perm in permutations(range(4))
    if all(i != j for i, j in enumerate(perm))
    and sum(i % 2 == j % 2 for i, j in enumerate(perm)) == 2
)


def episodes(split=None, pairing="gold"):
    """Iterate development examples. Counterpair the sensor view only, within split."""
    if pairing not in PAIRINGS:
        raise ValueError("unknown pairing")
    if split is None:
        for name in FAMILIES:
            yield from episodes(name, pairing)
        return
    if split not in FAMILIES:
        raise ValueError("unknown split")
    # Identical randomized enumeration for all views. Do not encode withdrawal
    # order via row parity or expose an entire single family in a short prefix.
    result = list(_pair(split, pairing))
    random.Random(1729).shuffle(result)
    yield from result


def _pair(split, pairing):
    rng = random.Random(1729)
    groups = _groups(split)
    families = [f.name for f in FAMILIES[split]]
    for (family, *calibration), rows in groups.items():
        if pairing == "gold":
            yield from rows
            continue
        if pairing == "shuffled":
            donors = [rows[i] for i in rng.choice(_SHUFFLES)]
        else:
            other = families[(families.index(family) + 1) % len(families)]
            pool = groups[(other, *calibration)]
            donors = [rng.choice(pool[:2])] * 2 + [rng.choice(pool[2:])] * 2
        for row, donor in zip(rows, donors):
            yield replace(row, trace=donor.trace, trace_id=donor.episode_id, pairing=pairing)


def falling_channel(trace, trace_order):
    """Read the one decrease from second 1 to 2 using only calibrated observations."""
    if (len(trace) != 3 or any(len(row) != 3 for row in trace)
            or len(trace_order) != 2 or len(set(trace_order)) != 2
            or any(type(col) is not int or col not in range(3) for col in trace_order)):
        raise ValueError("need three observations and two distinct channels")
    changed = [i for i, col in enumerate(trace_order) if trace[2][col] < trace[1][col]]
    if len(changed) != 1:
        raise ValueError("no unique decrease")
    return changed[0]


def _ceiling(rows, inputs):
    classes = {}
    for row in rows:
        counts = classes.setdefault(inputs(row), [0, 0])
        counts[row.retract] += 1
    return sum(max(counts) for counts in classes.values())


def report():
    """Record population fingerprints and the exact control counts, without training."""
    result = {"schema": "paired_episodes/1", "synthetic": True, "splits": {}}
    for split in FAMILIES:
        rows = list(episodes(split))
        stats = {
            "episodes": len(rows),
            "pairs": len({e.pair_id for e in rows}),
            "families": [f.name for f in FAMILIES[split]],
            "unique_text_pairs": len({(e.text, e.followup) for e in rows}),
            "unique_physical_paths": len({e.trajectory for e in rows}),
            "speed_mismatches": sum(e.mismatch for e in rows),
            "first_mention_correct": sum(e.retract == 0 for e in rows),
            "cutoff_1_ceiling": _ceiling(rows, lambda e: (e.trace_order, e.observations(1))),
            "uncalibrated_ceiling": _ceiling(rows, lambda e: e.trace),
            "swapped_correct": sum(falling_channel(e.trace, e.trace_order[::-1]) == e.retract
                                   for e in rows),
            "views": {},
        }
        for name in PAIRINGS:
            view = list(episodes(split, name))
            stats["views"][name] = {
                "falling_channel_correct": sum(falling_channel(e.trace, e.trace_order) == e.retract
                                               for e in view),
                "sha256": _digest([asdict(e) for e in view]),
            }
        result["splits"][split] = stats
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update the committed construction report")
    args = parser.parse_args()
    output = json.dumps(report(), indent=2) + "\n"
    if args.write:
        path = Path(__file__).parent / "results" / "paired_episodes.json"
        path.write_bytes(output.encode("utf-8"))
    else:
        print(output, end="")
