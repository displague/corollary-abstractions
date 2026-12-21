"""Opt-in conversational readings around a temporary, imagined share.

The reply is untrusted. Only the host may bind a proposed share to a known
quantity, check whether the user supplied it and calculate the result.

Predictions before live trials: an assumed preference, invitation to pick
a share, user-specified share, and a question about that share should yield
talk, choose, assume and calculate. Changing the source problem should yield
other. Check both the motivating dialogue and a different activity.
"""

from __future__ import annotations

from dataclasses import dataclass
import http.client
import json

if __package__:
    from . import local_dialogue as local
    from .quantity_literals import parse
else:
    import local_dialogue as local
    from quantity_literals import parse


@dataclass(frozen=True)
class Decision:
    kind: str
    reply: str = ""
    amount: int = 0
    unit: str = ""


_PROMPT = """Classify the latest utterance in a conversation. Read as the assistant. The user may ask you to imagine taking a portion of a whole. Pick the best category. Focus on the latest request, ignoring stale requests in the context. No tools or math.
conversation: ordinary conversation or hypothetical preference. No quantity requested.
assistant_picks_a_quantity: asked to decide a number for yourself, or pressed to repeat it.
user_assigns_quantity_to_assistant: the user specifies a number for YOU personally. In the user's message, "you" means the assistant.
calculate_from_assistant_share: asked to recall your choice or the resources required for your portion, including a short nudge to repeat an answer.
problem_change_or_new_math: new arithmetic problem or a correction to the original information.
For assistant_picks_a_quantity and user_assigns_quantity_to_assistant fill share_count and share_unit. Pick a modest share when invited. For conversation, use one concise, natural sentence in spoken_reply. Play along in the conditional first person. If asked about a preference, offer a specific hypothetical choice, e.g. "If I could, I'd go for ...". Never claim an actual life, taste, tool use or firsthand experience. Keep prose relevant, without numbers, emojis, stories or repetition. Leave unused fields empty or 0."""

_WITH_SHARE = """You are the assistant. You have a chosen imaginary share of a whole. Read the latest user message. If they want any amount or calculation about your share, or insist on an answer about it, set kind calculate_from_assistant_share and leave spoken_reply empty so a separate calculator can answer. Otherwise use conversation with a brief natural reply. Speak in conditional first person for imagined preferences. Never claim real personal experiences, tools or memory. No numerical answers in prose."""

_TALK = "conversation"
_PICK = "assistant_picks_a_quantity"
_ASSIGN = "user_assigns_quantity_to_assistant"
_MATH = "problem_change_or_new_math"
_APPLY = "calculate_from_assistant_share"


def alternatives(raw, text, problem):
    """Separate an invitation to pick an amount from a request for arithmetic."""
    properties = {
        "kind": {"type": "string", "enum": ["pick_an_option", "math_or_correction", "other"]},
        "selection": {"type": "integer", "enum": sorted(set(text.values))},
        "unit": {"type": "string"},
    }
    try:
        content = local.request({
            "model": local.MODEL, "stream": False,
            "format": {"type": "object", "properties": properties, "required": list(properties),
                       "additionalProperties": False},
            "messages": [
                {"role": "system", "content": (
                    "Identify the user's intention. If invited to choose among offered amounts, "
                    "use pick_an_option, pick a single offered value and give the unit. "
                    "Use math_or_correction for a word problem or a change to an existing "
                    "calculation. Use other for ordinary statements. Never calculate an answer. "
                    "For nonchoices fill selection with any listed number, and unit with an empty string.")},
                {"role": "user", "content": json.dumps({"background": problem, "current_turn": raw})}],
            "options": {"num_predict": 80, "temperature": 0, "seed": 11},
        })
        choice = json.loads(content, object_pairs_hook=local._unique)
        if not isinstance(choice, dict) or set(choice) != set(properties):
            return None
        n, unit = choice["selection"], choice["unit"]
        if (choice["kind"] == "pick_an_option" and type(n) is int and n in text.values
                and (unit == "" or _valid_share(n, unit))):
            return Decision("option", amount=n, unit=unit)
        if choice["kind"] == "other":
            return Decision("talk")
        return Decision("other") if choice["kind"] == "math_or_correction" else None
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError,
            AttributeError, RecursionError):
        return None


def _schema(has_value, has_share):
    # A supplied amount needs a numeric source. A calculation needs an
    # existing share. The model chooses among the available actions.
    actions = [_TALK]
    props = {"kind": {"type": "string", "enum": actions}, "spoken_reply": {"type": "string"}}
    if has_share and not has_value:
        actions.append(_APPLY)
    else:
        actions.extend([_ASSIGN, _MATH] if has_value else [_PICK])
        props.update(share_count={"type": "integer"}, share_unit={"type": "string"})
    return {"type": "object", "properties": props, "required": list(props),
            "additionalProperties": False}


def _valid_share(amount, unit):
    return (type(amount) is int and 1 <= amount <= 1_000_000
            and isinstance(unit, str) and 1 <= len(unit) <= 48
            and unit.strip() == unit and all(c.isalpha() or c == " " for c in unit))


def _decode(content, schema):
    data = json.loads(content, object_pairs_hook=local._unique)
    if not isinstance(data, dict) or set(data) != set(schema["properties"]):
        return None
    kind = data["kind"]
    if kind not in schema["properties"]["kind"]["enum"] or not isinstance(data["spoken_reply"], str):
        return None
    # Discard generated prose and any numerical guesses outside the
    # relevant channel. The host supplies the arithmetic and units.
    if kind == _TALK:
        reply = local.prose(data["spoken_reply"])
        return Decision("talk", reply) if reply else None
    if kind == _APPLY:
        return Decision("calculate")
    if kind == _MATH:
        return Decision("other")
    amount, unit = data["share_count"], data["share_unit"]
    if not _valid_share(amount, unit):
        return None
    return Decision("assume" if kind == _ASSIGN else "choose", amount=amount, unit=unit)


def respond(text, history, context, problem, choice) -> Decision | None:
    """Ask the installed loopback model once. Preserve the host's state."""
    try:
        if not isinstance(problem, str):
            return None
        if choice is not None and (not isinstance(choice, tuple) or len(choice) != 2
                                   or not _valid_share(*choice)):
            return None
        turns, state = local.bounded_turns(text, history, context, extra={
            "problem": problem, "imaginary_share": choice,
        })
        current = state.pop("current_turn")
        schema = _schema(parse(current) is not None or any(c.isnumeric() for c in current),
                         choice is not None)
        prompt = _PROMPT if "share_count" in schema["properties"] else _WITH_SHARE
        query = ("State: " + json.dumps(state) + "\nPast turns: " + json.dumps(turns)
                 + "\nClassify only the latest user message: " + current)
        content = local.request({
            "model": local.MODEL, "stream": False, "format": schema,
            "messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": query}],
            "options": {"num_predict": 128, "temperature": 0, "seed": 11},
        })
        decision = _decode(content, schema)
        # Let the ordinary conversation path supply a fresh reply rather than
        # echoing one of the preceding turns from structured context.
        if decision and decision.kind == "talk" and any(decision.reply == reply for _, reply in turns):
            return None
        return decision
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError,
            AttributeError, RecursionError):
        return None
