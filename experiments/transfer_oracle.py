"""Hand labels for transfer_blind.CASES, for evaluation only.

Offsets are zero-based positions from transfer_roles.tokens. The named
follow-ups inherit the question in context. A transfer needs an asserted
direction and a definite amount. The two changed-unit transfers are both
asserted and point to the head nouns "laces" and "bundles" respectively.
"""

_SKIP = (0, -1, -1, -1, -1, -1)


def _event(giver, recipient, amount, unit):
    return 1, giver, recipient, amount, unit, -1


def _query(target):
    return 2, -1, -1, -1, -1, target


FRAMES = {
    "active-1": (_event(0, 2, 3, 4), _event(1, 3, 4, 5), _SKIP, _query(4), _query(3)),
    "active-2": (_event(0, 2, 3, 4), _event(1, 6, 3, 4), _query(6), _query(2)),
    "active-3": (_event(0, 5, 2, 3), _event(0, 6, 2, 3), _SKIP, _query(4), _query(5)),
    "active-4": (_event(0, 2, 3, 4), _event(0, 5, 2, 3), _query(1), _query(6)),
    "active-5": (_event(2, 4, 5, 6), _event(3, 5, 6, 7), _SKIP, _query(6), _query(1)),
    "active-6": (_event(0, 5, 2, 3), _event(2, 8, 4, 5), _query(3), _query(6)),

    "receiving-1": (_event(5, 0, 2, 3), _event(5, 0, 2, 3), _query(2), _query(2)),
    "receiving-2": (_event(6, 0, 3, 4), _event(7, 1, 4, 5), _SKIP, _query(2), _query(3)),
    "receiving-3": (_event(5, 0, 2, 3), _event(5, 0, 2, 3), _query(4), _query(2)),
    "receiving-4": (_event(10, 8, 3, 4), _event(8, 6, 1, 2), _SKIP, _query(1), _query(3)),
    "receiving-5": (_event(5, 0, 2, 3), _event(6, 1, 3, 4), _query(2), _query(7)),
    "receiving-6": (_event(6, 0, 3, 4), _event(9, 3, 6, 7), _SKIP, _query(4), _query(2)),

    "mixed-1": (_event(0, 2, 3, 4), _event(5, 0, 2, 3), _SKIP, _query(4), _query(1)),
    "mixed-2": (_event(5, 0, 2, 3), _event(0, 3, 4, 5), _query(6), _query(5)),
    "mixed-3": (_event(0, 5, 2, 3), _event(9, 7, 2, 3), _SKIP, _query(6), _query(6)),
    "mixed-4": (_event(6, 0, 3, 4), _event(2, 8, 5, 6), _query(4), _query(6)),
    "mixed-5": (_event(7, 9, 3, 4), _event(5, 0, 2, 3), _query(5), _query(4)),
    "mixed-6": (_event(5, 0, 2, 3), _event(0, 3, 4, 5), _SKIP, _query(6), _query(3)),

    "negated": (_event(0, 2, 3, 4), _SKIP, _query(2)),
    "proposed": (_event(0, 2, 3, 4), _SKIP, _query(4)),
    "reported": (_event(0, 2, 3, 4), _SKIP, _query(11)),
    "missing-amount": (_event(5, 0, 2, 3), _SKIP, _query(6)),
    "changed-unit": (_event(0, 2, 3, 5), _event(0, 2, 3, 4), _query(6)),
    "ambiguous": (_event(0, 2, 3, 4), _SKIP, _query(2)),
}
