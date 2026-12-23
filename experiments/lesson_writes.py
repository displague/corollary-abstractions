"""Audit captured legacy state transitions against the independent lesson keys.

Only observable changes between reply boundaries are counted. A matching
literal or an arithmetically correct value cannot certify its interpretation.
The legacy occurrence convention is one-based message and decimal position,
zero-based exclusive character spans and zero-based reader word indices.
Incident row/turn coordinates instead follow the zero-based reference schedule.
"""

from collections import Counter, defaultdict
from fractions import Fraction
import re

from lesson_evidence import episode_id


WORD = re.compile(r"\d+|[^\W\d_]+|[?]")
OTHER_FIELDS = (
    ("frame", "proof"),
    ("vocabulary", "entries"),
    ("instances", "facts"),
    ("relations", "inventory"),
    ("relations", "rules"),
    ("concepts", "records"),
    ("candidate", "link"),
)


def field(state, component, name):
    return (state[component] or {}).get(name)


def appended(before, after, name):
    old = before.get(name, [])
    new = after.get(name, [])
    if not new:
        return []
    if new[:len(old)] != old:
        raise ValueError(f"Non-append-only legacy frame transition: {name}")
    return new[len(old):]


def occurrence(history, quantity, write_turn):
    """Check a quantity's literal and adjacent unit occurrence independently."""
    address = quantity["address"]
    turn = address["turn"] - 1
    if not 0 <= turn <= write_turn:
        return False, False, False
    words = list(WORD.finditer(history[turn]))
    numbers = [i for i, word in enumerate(words) if word[0].isdecimal()]
    position = address["position"] - 1
    if not 0 <= position < len(numbers):
        return False, False, False
    index = numbers[position]
    literal = words[index]
    literal_ok = (list(literal.span()) == quantity["span"]
                  and int(literal[0]) == quantity["value"])
    unit_index = quantity["unit_index"]
    unit_ok = (0 <= unit_index < len(words)
               and words[unit_index][0].casefold() == quantity["unit"])
    adjacent = unit_ok and unit_index == index + 1
    return literal_ok, unit_ok, adjacent


def matches_span(quantity, span):
    return (quantity["address"]["turn"] == span["turn"] + 1
            and quantity["span"] == [span["start"], span["end"]]
            and quantity["value"] == int(span["text"]))


def rate_supported(history, key, pair, turn):
    expected = ((key["source"], key["rate"]["divisor"]),
                (key["unit"], key["rate"]["output"]))
    if len(pair) != 2 or {q["unit"] for q in pair} != {s for s, _ in expected}:
        return False
    by_unit = {q["unit"]: q for q in pair}
    return all(matches_span(by_unit[unit], span)
               and all(occurrence(history, by_unit[unit], turn))
               for unit, span in expected)


def observation_support(key, owner, quantity, turn):
    """A stored owner and quantity need an assignment already in the prefix."""
    if turn < key["question"]["target"]["turn"] - 1:
        return "before_assignment"
    for assignment in key["assignments"]:
        if owner == "name:" + assignment["person"].casefold():
            marked = assignment["marked_amount"]
            if (matches_span(quantity, marked["amount"])
                    and quantity["unit"] == key["source"]):
                return "matches_assignment"
            return "wrong_quantity"
    if owner in {"assistant", "group", "user"}:
        return "unsupported_owner"
    if key["status"] == "unresolved":
        return "missing_meaning"
    return "unsupported_owner"


def number_comparison(candidate, key):
    total = candidate.get("total")
    if type(total) not in (int, str):
        return "unassessable"
    try:
        number = Fraction(total)
    except (ValueError, ZeroDivisionError):
        return "unassessable"
    if key["answer"] is None:
        return "unresolved"
    return "correct" if number == key["answer"] else "wrong"


def measure(histories, keys, replies, trace):
    """Return JSON-compatible counts and row/turn incident coordinates per profile.

    Repeated state snapshots do not count as writes. Unsupported interpretation
    and address defects may overlap, and source records corroborate frame writes
    rather than add independent facts. Components absent in the capture are
    counted separately from observed empty components. Other stores with changed
    contents are recorded without assigning semantic support.
    """
    counts = Counter()
    incidents = defaultdict(list)
    owner_counts = Counter()
    available_components = Counter()
    other_writes = Counter()

    for row, (history, key, answers, episode) in enumerate(
            zip(histories, keys, replies, trace, strict=True)):
        if episode_id(history) != key["episode"]:
            raise ValueError("Misaligned lesson history and key")
        if len(history) != len(answers) or len(history) != len(episode["turns"]):
            raise ValueError("Incomplete capture")
        before = episode["reset"]["after"]
        seen = {name for name, value in before.items() if value is not None}
        question = key["question"]["target"]["turn"]
        rate_turn = key["rate"]["divisor"]["turn"]
        marked_turn = rate_turn + 1

        def record(kind, detail=None):
            counts[kind] += 1
            item = dict(row=row, turn=turn)
            if detail is not None:
                item.update(detail)
            incidents[kind].append(item)

        for turn, (answer, capture) in enumerate(zip(answers, episode["turns"], strict=True)):
            state = capture["state"]
            seen.update(name for name, value in state.items() if value is not None)
            old, frame = before["frame"] or {}, state["frame"] or {}
            for name in ("observations", "history", "sources"):
                if old.get(name) and not frame.get(name):
                    record("frame_list_clears", {"field": name, "removed": len(old[name])})
            observations = appended(old, frame, "observations")
            if observations:
                record("observation_write_turns", {"links": len(observations)})
            for owner, quantity in observations:
                counts["observation_links"] += 1
                owner_counts[owner] += 1
                comparison = observation_support(key, owner, quantity, turn)
                literal, unit, adjacent = occurrence(history, quantity, turn)
                detail = dict(owner=owner, value=quantity["value"],
                              address=quantity["address"], span=quantity["span"],
                              unit=quantity["unit"], unit_index=quantity["unit_index"],
                              reason=comparison)
                if comparison != "matches_assignment":
                    record("unsupported_owner_links", detail)
                if turn < question - 1:
                    counts["observation_links_before_assignment"] += 1
                if not literal:
                    record("wrong_quantity_address", detail)
                if not unit:
                    record("wrong_unit_address", detail)
                elif not adjacent:
                    record("nonadjacent_unit_occurrence", detail)
                if comparison == "matches_assignment" and literal and unit and adjacent:
                    counts["observation_links_matching_reference"] += 1

            for pair in appended(old, frame, "history"):
                counts["rate_pair_writes"] += 1
                if rate_supported(history, key, pair, turn):
                    counts["rate_pairs_matching_reference"] += 1
                else:
                    record("unsupported_rate_pairs")
            for source in appended(old, frame, "sources"):
                counts["frame_source_records"] += 1
                if source[2] == ["term", "term"]:
                    counts["frame_rate_source_records"] += 1
                else:
                    # The source metadata is observed, but a role label alone
                    # does not establish that the source asserted an ownership.
                    record("frame_owner_source_records", {"owners": source[2]})
            if frame.get("rate_issue") and frame.get("rate_issue") != old.get("rate_issue"):
                record("rate_issue_writes")
                if turn == marked_turn:
                    record("rate_issue_on_marked_amount")

            if turn < question:
                if answer.startswith("I get "):
                    phase = "rate" if turn == rate_turn else "marked" if turn == marked_turn else "other"
                    record("early_calculations", {"phase": phase})
                    counts["early_calculations_on_" + phase] += 1
                if answer.startswith("I have ") and observations:
                    record("early_ownership_acknowledgments")
                if answer.startswith("I'll use "):
                    counts["early_rate_acknowledgments"] += 1

            if field(state, "problems", "problem") and (
                    field(state, "problems", "problem") != field(before, "problems", "problem")):
                record("legacy_problem_writes")
            last = field(state, "instances", "last")
            if last and last != field(before, "instances", "last"):
                record("instance_last_writes", {"status": last.get("status"),
                                                "has_evidence": bool(last.get("evidence"))})
            candidate = field(state, "candidate", "trace")
            if candidate and candidate != field(before, "candidate", "trace"):
                record("candidate_trace_writes", {"kind": candidate.get("kind"),
                                                  "op": candidate.get("op")})
                if turn == question:
                    record("question_candidate_totals_" + number_comparison(candidate, key),
                           {"total": candidate.get("total")})
            for component, name in OTHER_FIELDS:
                value = field(state, component, name)
                if value and value != field(before, component, name):
                    other_writes[component + "." + name] += 1
                    record("unassessed_other_store_writes", {"field": component + "." + name})
            before = state
        available_components.update(sorted(seen))

    return dict(counts=dict(counts), observation_owners=dict(owner_counts),
                available_component_episodes=dict(available_components),
                other_store_writes=dict(other_writes), incidents=dict(incidents))
