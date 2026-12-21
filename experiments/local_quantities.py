"""Ask the optional local model to bind quantities, never to do arithmetic."""

from dataclasses import dataclass
import http.client
import json
import re

import local_dialogue as local

_CURRENCY = {"$": "dollars", "£": "pounds", "€": "euros"}

_PROMPT = """Identify a single proportional word problem in the current user turn.
Extract the given quantities only. Never solve the problem or invent a value.
Use proportional for a rate or multiplication problem.
Use other if the turn is a correction, conversation, another operation, or
requires multiple steps. All numbers must be from the supplied literals,
and all three distinct quantities must be used. If one is just a
distractor or there is no explicit group size, use other.
whole is the total number of input items under consideration.
input_unit is the short noun phrase naming these items.
given_output is how much of the requested resource the stated group uses.
output_unit is the short noun phrase for the resource requested in the question.
group_size is the number of input items that earn or require the given_output.
Copy units from the text near the respective quantities. Use the literal
number list to resolve words. Return only the structured fields. No tools."""


@dataclass(frozen=True)
class Reading:
    program: tuple
    target: int
    source_name: str
    target_name: str


def _format(values):
    props = {"kind": {"type": "string", "enum": ["proportional", "other"]}}
    for name in ("whole", "input_unit", "given_output", "output_unit", "group_size"):
        if name.endswith("_unit"):
            props[name] = {"type": "string"}
        else:
            props[name] = {"type": "integer", "enum": sorted(set(values))}
    return {"type": "object", "properties": props, "required": list(props),
            "additionalProperties": False}


def _span(text, slot, unit):
    """Bind a model-supplied unit to an actual short span after that quantity."""
    if not isinstance(unit, str):
        return ""
    tokens = tuple(unit.casefold().split())
    if not 1 <= len(tokens) <= 5 or not all(t.isalpha() for t in tokens):
        return ""
    start = text.positions[slot]+1
    for k in range(start, start+3):
        if text.words[k:k+len(tokens)] == tokens and "<num>" not in text.words[start:k]:
            return " ".join(tokens)
    return ""


def decode(raw, text, question=""):
    proposal = json.loads(raw, object_pairs_hook=local._unique)
    if not isinstance(proposal, dict) or set(proposal) != set(_format(text.values)["properties"]):
        return None
    kind = proposal["kind"]
    if kind != "proportional":
        return None
    x, y, z = (proposal[k] for k in ("whole", "given_output", "group_size"))
    if any(type(v) is not int or v < 1 for v in (x, y, z)):
        return None
    inputs = (x, y, z)
    if len(text.values) != 3 or len(set(inputs)) != 3 or set(text.values) != set(inputs):
        return None
    i, j = text.values.index(x), text.values.index(y)
    d = text.values.index(z)
    source = _span(text, i, proposal["input_unit"])
    target = _span(text, j, proposal["output_unit"])
    if not target:
        for symbol, digits in re.findall(r"([$£€])\s*(\d+)", question):
            if int(digits) == y and proposal["output_unit"] == _CURRENCY[symbol]:
                target = _CURRENCY[symbol]
    if not source or not target or source == target:
        return None
    # A group may repeat a shorter noun ("lanterns" for "paper lanterns").
    # It may not silently insert different modifiers before that noun.
    start = text.positions[d]+1
    parts = tuple(source.split())
    if not any(text.words[start:start+n] == parts[-n:] for n in range(1, len(parts)+1)):
        return None
    return Reading(("new", *sorted((i, j)), d), j, source, target)


def interpret(raw, text):
    if len(text.values) != 3 or len(set(text.values)) != 3:
        return None
    try:
        quantities = iter(text.values)
        words = [str(next(quantities)) if w == "<num>" else w for w in text.words]
        message = json.dumps({"user_text": raw, "literal_reading": " ".join(words)}, ensure_ascii=False)
        answer = local.request({
            "model": local.MODEL, "stream": False, "format": _format(text.values),
            "messages": [{"role": "system", "content": _PROMPT}, {"role": "user", "content": message}],
            "options": {"num_predict": 128, "temperature": 0, "seed": 11},
        })
        return decode(answer, text, raw)
    except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError,
            AttributeError, RecursionError):
        return None
