"""Initial regular questions only. No replies, proofs, refusals or learned inputs.

A pair needs both requested items in both source orders. A decision hit needs
the right action. An outcome hit also needs the exact number on an answer.
Both are necessary conditions for full credit on a checked conversation.
"""

import re
from collections import Counter, defaultdict
from collections.abc import Callable, Hashable
from itertools import product

from .episodes import Case


Outcome = int | str
Pair = list[Case]
_ACTIONS = ("answer", "ask", "missing")


def _action(outcome: Outcome) -> str:
    return "answer" if isinstance(outcome, int) else outcome


def _expected(c: Case) -> Outcome:
    """ADR 0094 fixes the common value independently of the supplied lookup."""
    return 11 + 8 * c.s + 3 * c.q if c.state == 0 else _ACTIONS[c.state]


def _lookup(c: Case, column: int) -> Outcome:
    """Privileged reference with requested item and exact typed readings."""
    table = {(f.owner, f.container, f.item): f.capacity for f in c.facts}
    left, right = (table[owner, c.container, c.items[column]] for owner in c.owners)
    if left is None or right is None:
        if left != right:
            raise ValueError("Partial reading on a regular question")
        return "missing"
    return left if left == right else "ask"


def _counts(c: Case) -> tuple[int, ...]:
    """Expose only the four visible slot quantities in presentation order."""
    return tuple(f.count for f in c.facts)


def _rotation(c: Case) -> Outcome:
    """Use block zero's rule everywhere. No block or primary-state input.

    The decision uses the supplied other state and which column was asked.
    Only a predicted answer additionally copies the first target quantity.
    """
    other = _ACTIONS.index(_action(_lookup(c, 1 - c.q)))
    predicted = (other + (1 if c.q else -1)) % 3
    return _counts(c)[c.q] if predicted == 0 else _ACTIONS[predicted]


def _compare(numbers: tuple[int, ...], column: int) -> Outcome:
    """Treat every count as a capacity, including unrelated attributes."""
    return numbers[column] if numbers[column] == numbers[column + 2] else "ask"


def _literal(lines: tuple[str, ...], question: str, limits=None) -> Outcome:
    """Take the two numbered lines sharing most distinct words with the query.

    Break ties by source order. No roster, slot positions or attribute rules.
    A line contributes its first written integer. Fail closed on too few lines.
    """
    def words(text: str) -> set[str]:
        return set(re.findall(r"[^\W\d_]+", text.casefold()))

    query = words(question)
    ranked = []
    for i, line in enumerate(lines):
        match = re.search(r"\d+", line)
        if match:
            n = int(match.group()) if limits is None else limits.get(i)
            ranked.append((len(query & words(line)), n))
    ranked.sort(key=lambda entry: entry[0], reverse=True)
    if len(ranked) < 2:
        return "unresolved"
    first, second = ranked[0][1], ranked[1][1]
    if first is None or second is None:
        return "missing" if first is second else "unresolved"
    return first if first == second else "ask"


def _score(pairs: list[Pair], predict: Callable[[Case], Outcome]) -> dict[str, int]:
    decisions = outcomes = decision_pairs = outcome_pairs = 0
    for pair in pairs:
        turns = [(predict(c), _expected(c)) for c in pair]
        actions = sum(_action(pred) == _action(gold) for pred, gold in turns)
        exact = sum(pred == gold for pred, gold in turns)
        decisions += actions
        outcomes += exact
        decision_pairs += actions == 4
        outcome_pairs += exact == 4
    return dict(decisions=decisions, outcomes=outcomes,
                decision_pairs=decision_pairs, outcome_pairs=outcome_pairs)


def _ceiling(pairs: list[Pair], view: Callable[[Case], Hashable]) -> dict[str, int]:
    """Hindsight class majorities, never a fitted or achieved prediction.

    A deterministic rule must choose one action per visible input. For pairs,
    reject internally inconsistent requirements and allow the most frequent
    action vector per four-input tuple. This relaxation can ignore collisions
    between tuples, so also cap it at one pair per four possible turn hits.
    """
    singles: dict[Hashable, Counter[str]] = defaultdict(Counter)
    joint: dict[tuple[Hashable, ...], Counter[tuple[str, ...]]] = defaultdict(Counter)
    for pair in pairs:
        keys = tuple(view(c) for c in pair)
        actions = tuple(_action(_expected(c)) for c in pair)
        for key, action in zip(keys, actions):
            singles[key][action] += 1
        if len(set(zip(keys, actions))) == len(set(keys)):
            joint[keys][actions] += 1
    hits = sum(max(counts.values()) for counts in singles.values())
    joint_hits = sum(max(counts.values()) for counts in joint.values())
    return dict(classes=len(singles), decisions=hits,
                decision_pairs_upper_bound=min(hits // 4, joint_hits))


def _hide_targets(c: Case) -> Hashable:
    """Keep the question, positions, other two sentences and detour."""
    return c.question, tuple(
        None if i < 4 and i % 2 == c.q else line for i, line in enumerate(c.lines)
    )


def _original(pairs: list[Pair]) -> dict:
    """Quantities alone choose column zero for both questions.

    The stronger layout control gets the requested column too. First owner
    copies that column's first count, last number ignores the question. Slot
    counting sees four positions and asks whenever more than one is visible.
    """
    def masked(c):
        if c.question.count(c.items[c.q]) != 1:
            raise ValueError("Expected exactly one replaceable item")
        return c.lines, c.question.replace(c.items[c.q], "<item>")

    for pair in pairs:
        if masked(pair[0]) != masked(pair[1]) or masked(pair[2]) != masked(pair[3]):
            raise ValueError("Question mask leaked the requested item")
    controls = {
        "always_ask": _score(pairs, lambda c: "ask"),
        "first_owner": _score(pairs, lambda c: _counts(c)[c.q]),
        "last_number": _score(pairs, lambda c: _counts(c)[-1]),
        "slot_count": _score(pairs, lambda c: "ask" if len(_counts(c)) > 1 else "missing"),
        "quantity_only": _score(pairs, lambda c: _compare(_counts(c), 0)),
        "quantity_with_column": _score(pairs, lambda c: _compare(_counts(c), c.q)),
        "literal": _score(pairs, lambda c: _literal(c.lines, c.question)),
    }
    ceilings = {
        "masked_question_item": _ceiling(pairs, masked),
        "masked_target_lines": _ceiling(pairs, _hide_targets),
        "quantity_only": _ceiling(pairs, _counts),
        "quantity_with_column": _ceiling(pairs, lambda c: (_counts(c), c.q)),
    }
    # A full conversation success implies four correct initial decisions.
    # Supplied readings and the fixed rotation are outside the blind comparison.
    bound = max(
        max(row["decision_pairs"] for row in controls.values()),
        max(row["decision_pairs_upper_bound"] for row in ceilings.values()),
    )
    return {
        "turns": 4 * len(pairs), "pairs": len(pairs),
        "controls": controls,
        "supplied": {
            "literal_with_attributes": _score(pairs, lambda c: _literal(
                c.lines, c.question, {i: f.capacity for i, f in enumerate(c.facts)})),
            "fixed_rotation": _score(pairs, _rotation),
            "exact_lookup": _score(pairs, lambda c: _lookup(c, c.q)),
        },
        "ceilings": ceilings,
        "blind_decision_pairs_upper_bound": bound,
    }


def _changed(pairs: list[Pair]) -> dict:
    """The +45 shift exposes the target as the lower of the two ranges.

    Identify its column without the question, then compare just its counts.
    Identification by itself does not distinguish missing from different.
    """
    def lower(c: Case) -> int:
        numbers = _counts(c)
        return int(numbers[1] < numbers[0])

    turns = [(c, lower(c)) for pair in pairs for c in pair]
    predictions = [(_compare(_counts(c), column), _expected(c)) for c, column in turns]
    return {
        "turns": len(turns),
        "identified_item": sum(column == c.q for c, column in turns),
        "range_shortcut": {
            "decisions": sum(_action(x) == _action(y) for x, y in predictions),
            "outcomes": sum(x == y for x, y in predictions),
        },
    }


def report(schedule: list[Case]) -> dict:
    """Report one complete population, refitting no rule between blocks.

    Recompute pooled ceilings from pooled observations, never from block
    totals. Grouping keys are used to score coverage, never as observations.
    """
    regular = [c for c in schedule if c.variant == "regular"]
    index = {(c.s, c.b, c.p, c.o, c.q, c.revision): c for c in regular}
    grid = set(product(range(5), range(3), range(3), range(2), range(2), range(2)))
    if (len({c.population for c in regular}) != 1
            or len(index) != len(regular) or index.keys() != grid):
        raise ValueError("Expected one complete regular owner-choice schedule")

    result: dict[str, dict] = {"original": {}, "changed": {}}
    for revision, (name, summarize) in enumerate((("original", _original), ("changed", _changed))):
        pooled = []
        for b in range(3):
            pairs = [
                [index[s, b, p, o, q, revision] for o, q in product(range(2), repeat=2)]
                for s, p in product(range(5), range(3))
            ]
            result[name][str(b)] = summarize(pairs)
            pooled.extend(pairs)
        result[name]["all"] = summarize(pooled)
    return result
