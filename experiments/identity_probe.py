"""Development controls on resolved references. Compare raw chat separately."""

from fractions import Fraction
from itertools import permutations
import json

from entity_state import Episode, without


def audit():
    totals = {}
    for domain, names in {
        "quantities": ("mass", "speed"),
        "rooms": ("hall", "den"),
        "channels": ("axis left", "axis right"),
    }.items():
        scores = dict(resolved=0, complete_pairs=0, first=0, last=0, equality=0, swapped=0,
                      unclear=0, asked=0, stale_port_errors=0)
        for words in (names, ("zeld", "quiv")):
            for order in permutations(words):
                for slots in permutations(range(2)):
                    for ports in permutations(range(2)):
                        ep = Episode(slots)
                        ep.observe(order, (1, 1))
                        ep.accept(dict(zip(order, (Fraction(3), Fraction(2)))))
                        refs = tuple(ep.resolve(k) for k in order)
                        remap = tuple(order[i] for i in ports)
                        ep.observe(remap, (8, 7))
                        frame = tuple(event.ref for event in ep.history[-2:])
                        if frame != tuple(refs[i] for i in ports):
                            raise AssertionError("calibration lost an identity")
                        # Both interventions see the same prefix. Only the named
                        # referent of the correction differs. No future frame.
                        paired = True
                        for i in (0, 1):
                            target = frame[ports.index(i)]
                            expected = {refs[1-i]: Fraction((3, 2)[1-i])}
                            for policy, choice in (("first", refs[0]), ("last", refs[1]),
                                                   ("equality", target), ("swapped", refs[1-i])):
                                correct = without(ep.changes, choice) == expected
                                scores[policy] += int(correct)
                                if policy == "equality":
                                    paired &= correct
                            scores["stale_port_errors"] += int(frame[i] != target)
                            scores["resolved"] += 1
                        scores["complete_pairs"] += int(paired)
                        scores["unclear"] += 1
                        try:
                            ep.preview_withdrawal(ep.resolve("unknown"))
                        except ValueError:
                            scores["asked"] += 1
        totals[domain] = scores
    return totals


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
