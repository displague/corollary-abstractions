"""One chat's editable concept store. Readers never supply values or arithmetic."""

from dataclasses import dataclass, replace
import re

from external_rates import NUMBERS, UNSUPPORTED

ACTS = ("pass", "define", "count", "fill", "recall", "capacity", "total", "free")
LIMIT = 40
ARMS = ("replay", "english", "scratch")
DEFAULT_READER = "composed"  # Both live comparisons passed at 63f4fd2.


@dataclass(frozen=True)
class Proposal:
    act: str
    name: int = -1
    unit: int = -1
    number: int = -1


@dataclass(frozen=True)
class Request:
    tokens: tuple[str, ...]
    amounts: tuple[tuple[int, int], ...]
    active: str | None
    mentions: tuple[str, ...]
    contents: str | None


_TOKENS = r"[a-z]+|[0-9]+|[^\w\s]"


def tokenize(text):
    return tuple(re.findall(_TOKENS, text.casefold().replace("’", "'")))


def capitals(text, tokens):
    """Preserve orthography only if it aligns with the existing addresses."""
    words = re.findall(_TOKENS, text.replace("’", "'"), flags=re.I)
    if tuple(w.casefold() for w in words) != tokens:
        return (False,) * len(tokens)
    return tuple(w[0].isupper() for w in words)


def request(text, records, active):
    tokens = tokenize(text)
    if (not tokens or len(tokens) > LIMIT or UNSUPPORTED.intersection(tokens)
            or re.search(r"[^a-z0-9 ,'.?!:;’“”\x22]|[0-9][a-z]|[a-z][0-9]|[.,]\d", text, re.I)):
        return None
    values = tuple((i, int(t) if t.isdecimal() else NUMBERS[t])
                   for i, t in enumerate(tokens) if t.isdecimal() or t in NUMBERS)
    # "one" can be a pronoun. Let the learned pointer resolve its role.
    if (sum(tokens[i] != "one" for i, _ in values) > 1
            or any(not 0 < value <= 100_000_000 for _, value in values)):
        return None
    names = tuple(n for n in records if n in tokens or n+"s" in tokens)
    record = records.get(names[0] if names else active)
    return Request(tokens, values, active, names, record.unit if record else None)


@dataclass(frozen=True)
class Record:
    name: str
    unit: str
    capacity: int
    source: str
    count: int | None = None
    fill: int | None = None
    count_source: str = ""
    fill_source: str = ""


def register(registry, results, *, default=DEFAULT_READER):
    def factory(arm):
        from concept_reader import Composed, Panel
        if arm == "composed":
            return Composed(results / "concept-readers", "replay")
        return Panel(results / "concept-readers", arm)
    choices = ("composed", *ARMS)
    if default not in choices:
        raise ValueError("Unknown initial concept reader")
    for arm in sorted(choices, key=lambda name: name != default):
        registry.register("concepts", 1, arm, lambda arm=arm: factory(arm))


class Store:
    def __init__(self, binding, relation_binding=None, object_binding=None, claim_binding=None,
                 owner_binding=None, vocabulary_binding=None, gap_binding=None, speaker_binding=None):
        self.instances = None
        if owner_binding is not None:
            from owned import Instances
            self.instances = Instances(owner_binding, vocabulary_binding, gap_binding, speaker_binding)
        from relations import Relations
        self.binding = binding
        self.relations = Relations(relation_binding) if relation_binding else None
        self.objects = object_binding
        self.claims = claim_binding
        self.recover = False
        self.records = {}
        self.active = self.last = self.pending = None

    def _relation_response(self, utterance, proposal, text, compare):
        response = self.relations.accept(self.records, utterance, proposal, text)
        if response:
            answer, basis = response
            if compare:
                answer += f"\nTiny · {self.relations.binding.name} read {proposal.action}."
            if self.relations.last:
                self.pending = self.relations.last[0].rule.name
            elif utterance.tokens[proposal.source] in self.records:
                self.pending = utterance.tokens[proposal.source]
            return answer, basis

    def rule_question(self, text, compare):
        """An abstention on individual capacity can still permit a known rule query."""
        from relation_types import read
        if not self.relations or not self.relations.rules:
            return None
        turn = read(text)
        if turn and not turn.quantities:
            proposal = self.relations.binding.classify(turn)
            if getattr(proposal, "action", None) == "ask":
                return self._relation_response(turn, proposal, text, compare)

    def reply(self, text, compare=False):
        from object_roles import ORDINALS, Report, definition, inventory, read_turn
        import claims
        from relation_types import CONDITIONS, read
        from relations import valid

        if self.instances is not None:
            individual = self.instances.reply(text, self, compare)
            if individual is not None:
                return individual
        # Only the object reader can link a quantity to an out-of-order referent.
        turn = read_turn(text) if self.objects else None
        if turn and self.relations and len(turn.quantities) >= 2:
            mentioned = [r for r in self.records.values()
                         if r.name in turn.tokens or r.name+"s" in turn.tokens]
            if len(mentioned) == 1 and mentioned[0].name+"s" in turn.tokens:
                rec = mentioned[0]
                rules = self.relations.for_name(rec.name)
                if rules and self.objects.load() is None and any(t in ORDINALS for t in turn.tokens):
                    return None
                if rules and self.objects.load() is not None:
                    report = Report(turn.tokens, turn.quantities, rec.name+"s", rec.unit)
                    reading = self.objects.classify(report)
                    if getattr(reading, "action", None) == "incomplete":
                        self.pending = rec.name
                        return (f"How many {rec.unit} are in each {rec.name}? "
                                "Please give a number for every item, including zero.",
                                "I couldn't match every unit to an amount. I kept the previous record.")
                    values = inventory(turn, reading, rec)
                    if values is None:
                        return None
                    answer, basis = self.relations.record(self.records, rec, rules, values, text)
                    self.pending = rec.name
                    if compare:
                        answer += f"\nTiny · {self.objects.name} read {reading.action}."
                    return answer, basis
        utterance = proposal = None
        if self.relations and (self.records or self.recover):
            utterance = read(text)
            if utterance:
                names = [n for n in self.records if n in utterance.tokens]
                enabled = self.claims and self.claims.load() is not None
                if enabled and len(names) == 1:
                    rec = self.records[names[0]]
                    question = claims.Request(utterance.tokens, utterance.quantities, rec.name, rec.unit,
                                              capitals(text, utterance.tokens))
                    claim = self.claims.classify(question)
                    answer = claims.review(self.records, self.relations, question, claim, text)
                    if answer:
                        self.pending = rec.name
                        message, basis = answer
                        if compare:
                            message += (f"\nTiny · {self.claims.name} read {claim.kind} "
                                        f"({claim.rule.action}).")
                        return message, basis
                    if (isinstance(claim, claims.Claim) and claim.kind != "other"
                            and utterance.quantities):
                        # A recognized claim with invalid addresses cannot supply
                        # a new definition, count or fill through an older reader.
                        return None
                binding = self.relations.binding
                proposal = binding.classify(utterance)
                if enabled and getattr(proposal, "action", None) in CONDITIONS:
                    return None
                response = self._relation_response(utterance, proposal, text, compare)
                if response:
                    return response
        # Scope-gated readers must explicitly authorize definition fallback.
        # Missing weights, unreadable turns and inference errors cannot do so.
        gated = getattr(self.objects, "requires_approval", False) is True
        veto = gated
        if turn and turn.quantities and not any(
                n in turn.tokens or n+"s" in turn.tokens for n in self.records):
            reading = self.objects.classify(turn)
            if getattr(reading, "action", None) == "clarify":
                return ("What's the container called? Please give its capacity, including the unit.",
                        "I couldn't connect the name, amount and unit. I didn't store a definition.")
            alternate = definition(turn, reading)
            if alternate:
                return self._single(text, compare, alternate, self.objects)
            action = getattr(reading, "action", None)
            veto = action != "fallback" if gated else action == "pass"
        result = self._single(text, compare, veto=veto)
        if (not result and not veto and self.recover and self.relations and proposal
                and valid(proposal, utterance) and proposal.action == "define"):
            alternate = Proposal("define", proposal.source, proposal.target, proposal.number)
            return self._single(text, compare, alternate, self.relations.binding)
        return result

    def _single(self, text, compare, alternate=None, reader=None, *, veto=False):
        r = request(text, self.records, self.active)
        if not r or not self.binding:
            return None
        p = alternate or self.binding.classify(r)
        if not isinstance(p, Proposal) or p.act not in ACTS or p.act == "pass":
            return None
        if any(type(i) is not int or i < -1 or i >= len(r.tokens)
               for i in (p.name, p.unit, p.number)):
            return None
        name = r.tokens[p.name] if p.name >= 0 else None
        unit = r.tokens[p.unit] if p.unit >= 0 else None
        if any(not w.isalpha() or w in NUMBERS or len(w) > 48 for w in (name, unit) if w):
            return None
        value = dict(r.amounts).get(p.number)
        if ((p.act in ("define", "count", "fill")) != (value is not None)
                or any(i != p.number and r.tokens[i] != "one" for i, _ in r.amounts)):
            return None
        if len(r.amounts) > 1 and p.act != "fill" and not (alternate and reader is self.objects):
            return None
        if p.act == "define":
            if (veto or not name or not unit or not unit.endswith("s") or unit in (name, name+"s")
                    or len(self.records) >= 64):
                return None
            if name in self.records or r.mentions or name + "s" in self.records:
                return ("That conflicts with a term in this chat. I kept the original definition.",
                        "I need distinct terms for each definition.")
            if self.relations and any(name in (key, key+"s") or name+"s" == key
                                      for key in self.relations.rules):
                return None
            rec = Record(name, unit, value, text)
        else:
            if len(r.mentions) > 1:
                return None
            key = r.mentions[0] if r.mentions else r.active
            rec = self.records.get(key)
            if rec is None or (name and name not in (rec.name, rec.name + "s")):
                return None
            if unit and unit != rec.unit:
                return None
            if p.act in ("count", "recall") and not r.mentions:
                return None
            # A pointer to the singular term asks for the stored unit capacity.
            # Keep an aggregate separate when the chat already has a count.
            if (p.act == "capacity" and self.objects and name == rec.name
                    and name+"s" not in r.tokens and self.objects.load() is not None):
                p = replace(p, act="recall")
            if p.act == "count":
                rec = replace(rec, count=value, count_source=text, fill=None, fill_source="")
            if p.act == "fill":
                if rec.count is None:
                    return None
                if value > rec.capacity:
                    self.pending = rec.name
                    return (f"That exceeds the capacity of {rec.capacity} {rec.unit} per {rec.name}. "
                            "Which number should I use?", rec.source)
                rec = replace(rec, fill=value, fill_source=text)
        if p.act in ("capacity", "total", "free") and rec.count is None:
            return None
        inventory = self.relations and self.relations.inventory.get(rec.name)
        if p.act in ("total", "free") and rec.fill is None and not inventory:
            self.pending = rec.name
            return (f"I know the capacity, but how many {rec.unit} are in each {rec.name}?",
                    rec.source)
        if p.act in ("total", "free") and inventory:
            total = sum(inventory.values)
            free = rec.count * rec.capacity - total
            result = f"That's {total} {rec.unit} in all, with room for {free} more."
            basis = (f'You gave “{inventory.source}” I added the amounts to get {total}. '
                     f'{rec.count} × {rec.capacity} − {total} = {free}.')
        else:
            result, basis = describe(rec, p.act)
        if self.relations and p.act in ("count", "fill"):
            self.relations.inventory.pop(rec.name, None)
            if p.act == "fill" and rec.count <= 16 and self.relations.for_name(rec.name):
                detail, proof = self.relations.show(rec, self.relations.for_name(rec.name))
                result += " " + detail
                basis += " " + proof
        self.records[rec.name] = rec
        self.last = (p.act, rec)
        if compare:
            reader = reader or self.binding
            result += f"\nTiny · {reader.name} read {p.act}. I used this chat's definition."
        return result, basis


def describe(rec, act):
    name, unit, cap = rec.name, rec.unit, rec.capacity
    basis = f'You told me “{rec.source}”'
    if act in ("define", "recall"):
        return f"By your definition, a {name} can hold {cap} {unit}.", basis
    count = rec.count
    maximum = count * cap
    basis += f' Your count was “{rec.count_source}” {count} × {cap} = {maximum} {unit} of capacity.'
    if act in ("count", "capacity"):
        label = name if count == 1 else name + "s"
        return f"{count} {label} can hold up to {maximum} {unit}.", basis
    used = count * rec.fill
    left = maximum - used
    basis += (f' You said “{rec.fill_source}” {count} × {rec.fill} = {used} in use. '
              f'{maximum} − {used} = {left} spaces left.')
    return f"That's {used} {unit} in all, with room for {left} more.", basis
