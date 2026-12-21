"""Evaluate typed plans without saving any source words, quantities or answers.

Teacher-forced predictions receive the gold history. A second replay uses
only earlier predictions. Whole credit requires every replay program, while
final-state credit allows recovery after an earlier mistake.
"""

from dataclasses import replace

KINDS = ("new", "edit", "pass")


def _gold(row):
    if row["kind"] == "new":
        i, j = sorted(row["pair"])
        return "new", i, j, row.get("divisor", -1)
    if row["kind"] == "edit":
        return "edit", row["slot"], row["value"]
    if row["kind"] != "pass":
        raise ValueError("Unknown reference kind")
    return ("pass",)


def _step(state, text, program, *, reference=False):
    """Keep the expression, all mentions and their masked context together."""
    last, expression = state
    if program == ("pass",):
        return state
    if program[0] == "new":
        _, i, j, k = program
        if text is None or (0 <= i < j < len(text.values) and -1 <= k < len(text.values)):
            return text, program
    elif program[0] == "edit":
        _, slot, value = program
        if reference and expression and (last is None or text is None):
            # A declined parse means no usable teacher history until a new plan.
            return None, expression
        if (last is not None and text is not None and 0 <= slot < len(last.values)
                and 0 <= value < len(text.values)):
            updated = list(last.values)
            updated[slot] = text.values[value]
            return replace(last, values=tuple(updated)), expression
    if reference:
        raise ValueError("Unusable reference indices")
    # A guess may refer to a slot lost through an earlier rollout error.
    return state


def evaluate(dialogues, predict, parse=None):
    """Return JSON-ready counts. Misses are passes on a requested new plan or edit.

    Pair and divisor scores use all gold new turns (including no divisor).
    The with_divisor counts isolate explicit denominators. Outcomes use
    one-based dialogue.turn IDs and zero-based mention indices.
    """
    if parse is None:
        if __package__:
            from .quantity_reader import parse
        else:
            from quantity_reader import parse

    counts = dict.fromkeys((
        "turns", "kind_correct", "exact", "pair_correct", "divisor_correct", "new_correct",
        "with_divisor", "with_divisor_correct", "edit_correct", "new_as_edit", "missed",
        "unsupported", "whole_correct", "final_state_correct",
    ), 0)
    confusion = {k: dict.fromkeys(KINDS, 0) for k in KINDS}
    outcomes = []
    for d, dialogue in enumerate(dialogues, 1):
        if not dialogue:
            raise ValueError("Empty dialogue")
        teacher = rollout = (None, None)
        whole = True
        for t, row in enumerate(dialogue, 1):
            text = parse(row["text"])
            gold = _gold(row)
            pred = predict(text, teacher[0]) if text is not None else ("pass",)
            guess = predict(text, rollout[0]) if text is not None else ("pass",)
            teacher = _step(teacher, text, gold, reference=True)
            rollout = _step(rollout, text, guess)
            whole &= guess == gold
            kind, actual = gold[0], pred[0]
            confusion[kind][actual] += 1
            counts["turns"] += 1
            counts["unsupported"] += text is None
            counts["kind_correct"] += kind == actual
            counts["exact"] += pred == gold
            counts["missed"] += actual == "pass" and kind != "pass"
            if kind == "new":
                counts["new_as_edit"] += actual == "edit"
                counts["new_correct"] += pred == gold
                counts["pair_correct"] += actual == "new" and pred[1:3] == gold[1:3]
                divisor = actual == "new" and pred[3] == gold[3]
                counts["divisor_correct"] += divisor
                if gold[3] != -1:
                    counts["with_divisor"] += 1
                    counts["with_divisor_correct"] += divisor
            elif kind == "edit":
                counts["edit_correct"] += pred == gold
            outcomes.append(dict(id=f"{d}.{t}", gold=list(gold), pred=list(pred), rollout=list(guess)))
        counts["whole_correct"] += whole and rollout == teacher
        counts["final_state_correct"] += rollout == teacher

    report = dict(counts, dialogues=len(dialogues), confusion=confusion, outcomes=outcomes)
    if (dialogues and len(dialogues) % 2 == 0 and all(len(d) == 2 for d in dialogues)
            and all(a[1]["text"] == b[1]["text"] for a, b in zip(dialogues[::2], dialogues[1::2]))):
        both_exact = both_kind = 0
        for pair in zip(outcomes[1::4], outcomes[3::4], strict=True):
            both_exact += all(o["pred"] == o["gold"] for o in pair)
            both_kind += all(o["pred"][0] == o["gold"][0] for o in pair)
        report["paired"] = dict(count=len(dialogues) // 2, both_exact=both_exact, both_kind=both_kind)
    return report
