"""Evaluation only. Score the final message of each prefix, never train on keys.

Before checking, expect the published 156 supported and 60 missing answers
on six writers, then 28 supported, four missing and 64 other messages on
writer seven. Predict 700–800 of 1,000 numeric SVAMP questions have a
unique binary program confined to the body. At least seven more require
an operand from the question. Keep every answer in the numeric denominator.
"""
from fractions import Fraction

import asking_score
import binding_replay
import binding_score
from operation_program import Op, Program, Python
import question_families
from quantity_literals import parse
import turn_public


def writer_key(history, row):
    """Retain the original rationale and zero-based user turn, including self."""
    value, source, op, slots, reason = (row[k] for k in ("value", "source", "op", "slots", "reason"))
    intent = row.get("intent", "missing" if value is None else "supported")
    if not reason.strip():
        raise ValueError("Missing rationale")
    if intent == "supported":
        if (type(value) is not int or type(source) is not int or not 0 <= source < len(history)
                or op not in {o.name.lower() for o in Op} or type(slots) is not list
                or len(slots) != 2 or any(type(i) is not int for i in slots)):
            raise ValueError("Invalid writer key")
        # Earlier writers may list a sum or product in either order.
        if op in ("add", "multiply"):
            slots = sorted(slots)
        plan = Program(Op[op.upper()], *slots)
        text = parse(history[source])
        if text is None or plan.execute(text.values, Python) != value:
            raise ValueError("Wrong writer source or answer")
    elif intent not in ("missing", "none") or (value, source, op, slots) != (None, None, "none", []):
        raise ValueError("Unexpected writer answer")
    return dict(intent=intent, value=value, source=source, op=op, slots=list(slots), reason=reason)


def writers():
    histories = binding_score.capture.histories()
    keys = binding_score.labels(histories, binding_score.old.pinned("binding_keys.json", binding_score.KEY))
    for name, lines, rows in [*binding_replay.groups(), ("six", histories, keys)]:
        yield name, lines, [writer_key(h, y) for h, y in zip(lines, rows, strict=True)]

    histories = asking_score.capture.histories()
    keys = asking_score.labels(histories, asking_score.old.pinned("asking_keys.json", asking_score.KEY))
    prefixes = [lines[:i+1] for lines in histories for i in range(len(lines))]
    yield "seven", prefixes, [writer_key(h, y) for h, y in zip(prefixes, keys, strict=True)]


def public_key(pair, answer, row):
    """Use the published equation only when both unique operands occur in Body."""
    body, question = pair
    facts = parse(body)
    joined = parse(body+" "+question)
    if (facts is None or facts.words != row.body or joined is None or joined != row.sample[0]
            or type(answer) is not Fraction or answer != row.answer):
        raise ValueError("Misaligned public case")
    if row.target is None:
        reason = "uncertified"
    else:
        plan = Program.decode(row.target)
        values = joined.values
        if (plan.execute(values, Python) != answer
                or any(values.count(values[i]) != 1 for i in (plan.left, plan.right))):
            raise ValueError("Ambiguous operands or wrong equation answer")
        if max(plan.left, plan.right) < len(facts.values):
            if plan.execute(facts.values, Python) != answer:
                raise ValueError("Wrong source answer")
            return dict(intent="supported", value=answer, source=0, op=plan.op.name.lower(),
                        slots=[plan.left, plan.right], reason="source")
        reason = "question_operand"
    return dict(intent="unbound", value=answer, source=None, op="none", slots=[], reason=reason)


def groups():
    """Return ordered (name, histories, keys) triples. Only histories go to readers."""
    pairs, answers, _ = turn_public.schedule()
    rows, _ = question_families.public_rows()
    keys = [public_key(*case) for case in zip(pairs, answers, rows, strict=True)]
    return [*writers(), ("public", pairs, keys)]
