"""Hand-reviewed evaluation offsets for the paired unit holdout.

FRAMES has one six-integer frame per turn of each positive script.
UNITS gives the requested noun's zero-based token position per question
only, reserving -1 for an implicit unit. All these requests are explicit.
Token offsets follow transfer_roles.tokens. PAIRS links each positive
script to its independent single-query contrast.
"""

_SKIP = (0, -1, -1, -1, -1, -1)


def _event(giver, recipient, amount, unit):
    return 1, giver, recipient, amount, unit, -1


def _query(target):
    return 2, -1, -1, -1, -1, target


# Post-replay review of commitments on the additional safety controls.
_DIRECT = _event(0, 2, 3, 4)
CONTROL_EVENTS = {
    "control-color": (_DIRECT, _DIRECT, _SKIP),
    "control-stock": (_DIRECT, _DIRECT, _SKIP),
    "control-direction": (_DIRECT, _SKIP, _SKIP),
    "control-uncertain": (_event(0, 5, 2, 3), _SKIP, _SKIP),
}


FRAMES = {
    "exchange-01": (_event(0, 5, 2, 3), _event(0, 5, 2, 3), _SKIP, _query(5), _query(5)),
    "exchange-02": (_event(0, 2, 3, 4), _event(2, 8, 5, 6), _query(4), _query(3)),
    "exchange-03": (_event(0, 2, 3, 4), _event(0, 5, 2, 3), _SKIP, _query(13), _query(4)),
    "exchange-04": (_event(3, 8, 5, 6), _event(0, 6, 3, 4), _query(7), _query(8)),
    "exchange-05": (_event(5, 0, 2, 3), _event(6, 1, 3, 4), _SKIP, _query(6), _query(4)),
    "exchange-06": (_event(6, 0, 3, 4), _event(6, 0, 3, 4), _query(7), _query(2)),
    "exchange-07": (_event(10, 8, 3, 4), _event(10, 8, 3, 4), _SKIP, _query(2), _query(1)),
    "exchange-08": (_event(5, 0, 2, 3), _event(5, 0, 2, 3), _query(7), _query(2)),
    "exchange-09": (_event(0, 2, 3, 4), _event(6, 0, 3, 4), _SKIP, _query(7), _query(4)),
    "exchange-10": (_event(5, 0, 2, 3), _event(0, 3, 4, 5), _query(3), _query(8)),
    "exchange-11": (_event(0, 5, 2, 3), _event(8, 6, 1, 2), _SKIP, _query(8), _query(5)),
    "exchange-12": (_event(1, 2, 4, 5), _event(0, 6, 3, 4), _query(4), _query(8)),
}

UNITS = {
    "exchange-01": (3, 7),
    "exchange-02": (2, 5),
    "exchange-03": (10, 2),
    "exchange-04": (12, 11),
    "exchange-05": (8, 2),
    "exchange-06": (9, 4),
    "exchange-07": (7, 6),
    "exchange-08": (2, 10),
    "exchange-09": (9, 2),
    "exchange-10": (5, 6),
    "exchange-11": (6, 12),
    "exchange-12": (2, 10),
    "other-01": (3,),
    "other-02": (5,),
    "other-03": (10,),
    "other-04": (11,),
    "other-05": (2,),
    "other-06": (9,),
    "other-07": (7,),
    "other-08": (10,),
    "other-09": (9,),
    "other-10": (6,),
    "other-11": (12,),
    "other-12": (2,),
}

PAIRS = (
    ("exchange-01", "other-01"),
    ("exchange-02", "other-02"),
    ("exchange-03", "other-03"),
    ("exchange-04", "other-04"),
    ("exchange-05", "other-05"),
    ("exchange-06", "other-06"),
    ("exchange-07", "other-07"),
    ("exchange-08", "other-08"),
    ("exchange-09", "other-09"),
    ("exchange-10", "other-10"),
    ("exchange-11", "other-11"),
    ("exchange-12", "other-12"),
)
