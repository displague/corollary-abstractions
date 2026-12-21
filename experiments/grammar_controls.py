"""Frozen structural controls for rate and duration edits.

Prediction: a deterministic bag-of-words reader can get at most one side of
each pair right. Score edits or the resulting (rate, span) state, since swapping
the two multipliers preserves their product. No training data is used here.
"""

from collections.abc import Iterator


Program = list[list[str]]


def pairs() -> Iterator[tuple[str, Program, str, Program]]:
    """Yield fresh programs in the order in which edits are requested."""
    # Exchange the field to change with the field to preserve.
    for frame, rate, span, factor in (
        ("Please double the {} and leave the {} as it is.", "rate", "duration", "2"),
        (
            "Could we keep the {1} unchanged but halve the {0} instead?",
            "daily distance",
            "number of days",
            "1/2",
        ),
        (
            "It's the {} I want to triple, not the {} in this plan.",
            "rate",
            "duration",
            "3",
        ),
        (
            "Instead of changing the {1} could you cut the {0} in half?",
            "daily distance",
            "duration",
            "1/2",
        ),
        (
            "Can we use twice the {} while keeping the {} fixed?",
            "rate",
            "number of days",
            "2",
        ),
        ("Keep the {1} the same and triple the {0} for me.", "speed", "duration", "3"),
    ):
        yield (
            frame.format(rate, span),
            [["rate", factor]],
            frame.format(span, rate),
            [["span", factor]],
        )

    # Exchange the chosen multiplier with a rejected or superseded one.
    for frame, field, a, b in (
        ("Please {} the rate rather than {} it.", "rate", "halve", "double"),
        (
            "I'd like to {} the duration but I don't want to {} it.",
            "span",
            "triple",
            "halve",
        ),
        (
            "If we can either {1} or {0} the daily distance, let's go with the latter.",
            "rate",
            "double",
            "triple",
        ),
        (
            "Don't {1} the number of days after all. Please {0} it instead.",
            "span",
            "triple",
            "halve",
        ),
        (
            "Set my rate to {} the original value instead of {} the original value.",
            "rate",
            "twice",
            "half",
        ),
        (
            "Wasn't the plan to {1} the duration? I'd prefer to {0} it now.",
            "span",
            "halve",
            "double",
        ),
    ):
        yield (
            frame.format(a, b),
            [[field, _FACTOR[a]]],
            frame.format(b, a),
            [[field, _FACTOR[b]]],
        )

    # Both edits apply. Their attachment determines the resulting state.
    for frame, first, second, a, b in (
        (
            "First {} the daily distance and then {} the number of days.",
            "rate",
            "span",
            "halve",
            "double",
        ),
        (
            "Can we {} the duration and also {} the rate?",
            "span",
            "rate",
            "triple",
            "halve",
        ),
        ("Let's {} the rate while we {} the time.", "rate", "span", "double", "triple"),
        (
            "I'd like {} the number of days and {} the daily distance.",
            "span",
            "rate",
            "half",
            "twice",
        ),
        (
            "For the rate use {} its old value and for the duration use {} its old value.",
            "rate",
            "span",
            "twice",
            "half",
        ),
        (
            "The plan is to {} the duration first and {} the speed next.",
            "span",
            "rate",
            "halve",
            "triple",
        ),
    ):
        yield (
            frame.format(a, b),
            [[first, _FACTOR[a]], [second, _FACTOR[b]]],
            frame.format(b, a),
            [[first, _FACTOR[b]], [second, _FACTOR[a]]],
        )

    # Reverse the scope of a negation or a preference, including no-op choices.
    yield (
        "Please do double the rate and do not halve the duration.",
        [["rate", "2"]],
        "Please do not double the rate and do halve the duration.",
        [["span", "1/2"]],
    )
    yield (
        "Let's halve the daily distance rather than triple the number of days for this trip.",
        [["rate", "1/2"]],
        "Let's triple the number of days rather than halve the daily distance for this trip.",
        [["span", "3"]],
    )
    yield (
        "Don't triple the speed after all. Let's double the duration instead.",
        [["span", "2"]],
        "Don't double the duration after all. Let's triple the speed instead.",
        [["rate", "3"]],
    )
    yield (
        "My first idea was to halve the duration but I decided to triple the rate instead.",
        [["rate", "3"]],
        "My first idea was to triple the rate but I decided to halve the duration instead.",
        [["span", "1/2"]],
    )
    yield (
        "I want to keep the rate unchanged and not double it for now.",
        [],
        "I want to double the rate and not keep it unchanged for now.",
        [["rate", "2"]],
    )
    yield (
        "For the duration please halve it rather than leave it alone this time.",
        [["span", "1/2"]],
        "For the duration please leave it alone rather than halve it this time.",
        [],
    )


_FACTOR = {"half": "1/2", "halve": "1/2", "twice": "2", "double": "2", "triple": "3"}
