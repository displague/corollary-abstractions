"""Bounded speech acts about a conditional rule. Chat owns all persistent facts."""

from dataclasses import dataclass, replace

from relation_types import CONDITIONS, Parse, Utterance
from relations import Rule, extract

KINDS = ("other", "assert", "ask", "uncertain", "deny", "report", "assistant")
OPS = ("other", *CONDITIONS)


@dataclass(frozen=True)
class Request(Utterance):
    name: str
    unit: str
    capitals: tuple[bool, ...] = ()


@dataclass(frozen=True)
class Claim:
    kind: str
    rule: Parse
    speaker: int = -1


@dataclass(frozen=True)
class Interpretation:
    kind: str
    who: str
    rule: Rule


def register(registry, results, *, default="paired"):
    def factory(name):
        if name in ("cased", "folded"):
            from claim_case import RolePanel
            return RolePanel(results, name)
        if name == "source":
            from claim_source import Checked
            return Checked(results)
        if name == "agreement":
            from claim_reader import Agreement
            return Agreement(results / "claim-units")
        from claim_reader import Panel
        folder = {"initial": "claim-readers", "units": "claim-units",
                  "context": "claim-context"}.get(name, "claim-pairs")
        arm = name if name in ("plain", "pool") else "marked"
        return Panel(results / folder, arm)

    names = ("initial", "paired", "plain", "pool", "units", "context", "agreement", "source",
             "cased", "folded")
    if default not in names:
        raise ValueError("Unknown claim reader")
    for name in sorted(names, key=lambda n: n != default):
        registry.register("claims", 1, name, lambda name=name: factory(name))


def interpret(records, turn, proposal, text):
    if (not isinstance(turn, Request) or not isinstance(proposal, Claim)
            or proposal.kind not in (*KINDS[1:], "unattributed")
            or type(proposal.speaker) is not int):
        return None
    rec = records.get(turn.name)
    if rec is None or turn.unit != rec.unit:
        return None
    p = proposal.rule
    rule = extract(p, turn, text)
    if not rule or rule.name != rec.name or rule.label in (rec.unit, rec.unit[:-1]):
        return None
    if rule.limit is not None and p.unit < 0:
        return None
    if p.unit >= 0 and (p.unit in (p.source, p.target)
                        or turn.tokens[p.unit] not in (rec.unit, rec.unit[:-1])):
        return None
    i = proposal.speaker
    if proposal.kind == "report":
        if not 0 <= i < len(turn.tokens) or i in (p.source, p.target, p.number, p.unit):
            return None
        who = turn.tokens[i]
        if (not who.isalpha() or len(who) > 48 or i in dict(turn.quantities)
                or who in (rule.name, rule.label, rec.unit, rec.unit[:-1])):
            return None
    elif i != -1:
        return None
    else:
        who = {"assistant": "assistant", "unattributed": "unknown"}.get(proposal.kind, "user")
    return Interpretation(proposal.kind, who, rule)


def review(records, relations, turn, proposal, text):
    """Only an adopted rule may reach the interpreter's write path."""
    relations.claim = None
    value = interpret(records, turn, proposal, text)
    if value is None:
        return None
    rule, kind = value.rule, value.kind
    if kind == "assert":
        # The unit pointer was already verified, including regular singulars.
        result = relations.accept(records, turn, replace(proposal.rule, unit=-1), text)
        if result:
            relations.claim = value
        return result
    relations.claim = value
    existing = relations.rules.get(rule.label)
    if kind == "ask" and existing:
        same = (existing.name, existing.op, existing.limit) == (rule.name, rule.op, rule.limit)
        answer = "Yes, that matches the rule you gave me." if same else "I have a different rule."
        return answer, f'You told me “{existing.source}”'
    message = {
        "ask": "I don't have an established rule for that.",
        "uncertain": "That sounds uncertain.",
        "deny": "I understand you're rejecting that rule.",
        "report": f"I understand that's {value.who.capitalize()}'s claim.",
        "assistant": "You're attributing that claim to me. I can't confirm I said it.",
        "unattributed": "I can't tell who made that claim.",
    }[kind]
    answer = f"{message} I haven't changed the rules for {rule.label}."
    return answer, f'I read “{text}” as a question or a claim you have not adopted.'
