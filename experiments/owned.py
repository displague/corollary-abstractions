"""Validated capacity claims. Ownership, attribution and stance are independent."""

from dataclasses import dataclass, replace

from concepts import Proposal, capitals, tokenize
from relation_types import NUMERALS, Utterance, read

ACTS = ("assert", "correct", "deny", "uncertain", "ask")
SCOPES = ("individual", "class")
SOURCES = ("direct", "attributed")


@dataclass(frozen=True)
class Request(Utterance):
    capitals: tuple[bool, ...]


@dataclass(frozen=True)
class SpeakerInput:
    turn: Request
    people: frozenset[str]


@dataclass(frozen=True)
class Speaker:
    index: int


@dataclass(frozen=True)
class Participants:
    name: int
    unit: int
    number: int
    owner: int
    speaker: int
    listener: int


def request(text):
    turn = read(text)
    if turn:
        return Request(turn.tokens, turn.quantities, capitals(text, turn.tokens))


@dataclass(frozen=True)
class Reading:
    act: str
    scope: str
    source: str
    name: int
    unit: int
    number: int = -1
    owner: int = -1
    speaker: int = -1


@dataclass(frozen=True)
class NoteReading(Reading):
    """A current count or hypothetical limit, with no permission to store either."""


@dataclass(frozen=True)
class Claim:
    act: str
    name: str
    unit: str
    amount: int | None
    owner: str | None
    speaker: str | None
    text: str


@dataclass(frozen=True)
class Decision:
    claim: Claim
    status: str
    value: int | None = None
    evidence: str | None = None


@dataclass(frozen=True, kw_only=True)
class ReportReading(Reading):
    tentative: bool
    possible: bool


@dataclass(frozen=True)
class OpenReport(ReportReading):
    """A vote on everything except the speaker. Never a claim on its own."""


@dataclass(frozen=True, kw_only=True)
class ReportDecision(Decision):
    tentative: bool
    possible: bool


@dataclass(frozen=True, kw_only=True)
class ParticipantDecision(ReportDecision):
    listener: str


@dataclass(frozen=True, kw_only=True)
class CheckAssertion(Reading):
    """Opt in to clarification. A split vote is never permission to assert a fact."""
    split: bool


@dataclass(frozen=True, kw_only=True)
class Clarification(Decision):
    original: Claim
    alternative: Claim


def interpret(turn, p, text):
    if isinstance(turn, Request) and request(text) == turn:
        return _addressed(turn, p, text)


def _addressed(turn, p, text):
    if (not isinstance(p, Reading) or isinstance(p, OpenReport) or not isinstance(turn, Request)
            or p.scope not in SCOPES or p.source not in SOURCES):
        return None
    if isinstance(p, NoteReading):
        if (type(p) is not NoteReading or p.act not in ("contents", "assume")
                or p.scope != "individual" or p.source != "direct"):
            return None
    elif p.act not in ACTS:
        return None
    if isinstance(p, ReportReading):
        if (type(p.tentative) is not bool or type(p.possible) is not bool
                or p.source != "attributed" or p.scope != "individual"
                or p.act != ("uncertain" if p.tentative or p.possible else "assert")):
            return None
    if isinstance(p, CheckAssertion) and (
            type(p.split) is not bool or (p.act, p.scope, p.source) != ("assert", "individual", "direct")):
        return None
    tokens = turn.tokens
    roles = (p.name, p.unit, p.number, p.owner, p.speaker)
    if (any(type(i) is not int or not -1 <= i < len(tokens) for i in roles)
            or min(p.name, p.unit) < 0 or (p.owner >= 0) != (p.scope == "individual")
            or (p.speaker >= 0) != (p.source == "attributed")
            or (p.speaker >= 0 and p.act in ("ask", "correct"))):
        return None
    assigned = [i for i in roles if i >= 0]
    if len(set(assigned)) != len(assigned):
        return None
    if any(not tokens[i].isalpha() or tokens[i] in NUMERALS or len(tokens[i]) > 48
           for i in (p.owner, p.speaker, p.name, p.unit) if i >= 0):
        return None
    if p.act == "ask":
        if p.number != -1 or turn.quantities:
            return None
        amount = None
    else:
        if len(turn.quantities) != 1 or turn.quantities[0][0] != p.number:
            return None
        amount = turn.quantities[0][1]
        if amount <= 0:
            return None
    name, unit = tokens[p.name], tokens[p.unit]
    if not unit.endswith("s") or unit in (name, name+"s"):
        return None
    act = "unresolved" if isinstance(p, CheckAssertion) and p.split else p.act
    return Claim(act, name, unit, amount, tokens[p.owner] if p.owner >= 0 else None,
                 tokens[p.speaker] if p.speaker >= 0 else None, text)


class Instances:
    """One instance per (owner, term) in this experiment. Only direct facts persist."""

    def __init__(self, binding, vocabulary_binding=None, gap_binding=None, speaker_binding=None,
                 participants=None):
        self.binding = binding
        self.gap_binding = gap_binding
        self.speaker_binding = speaker_binding
        self.participants = participants
        self.pending_word = None
        self.words = None
        if vocabulary_binding is not None:
            from report_vocabulary import Vocabulary
            self.words = Vocabulary(vocabulary_binding)
        self.facts = {}
        # A proposed alternative is never used as a fact. The fact count bounds this table too.
        self.disputes = {}
        self.last = None

    def _clarify(self, claim, subject, fact, alternative):
        self.last = Clarification(claim, "clarify", original=fact, alternative=alternative)
        return (f"I have conflicting limits for {subject}. Is the capacity {fact.amount} "
                f"or {alternative.amount} {fact.unit}? Please state the correct limit.",
                f'I first used “{fact.text}” and then saw “{alternative.text}”')

    def _ask_word(self, turn, text, store):
        from report_vocabulary import Gap, Pending, occupied, unknown

        proposal = self.gap_binding.classify(turn)
        familiar = getattr(self.words.binding.load(), "familiar", None)
        if (type(proposal) is not Gap or not isinstance(familiar, frozenset)
                or not unknown(turn, proposal.index, familiar)):
            return None
        word = turn.tokens[proposal.index]
        if word in self.words.entries or occupied(word, store):
            return None
        if self.words.full:
            return ("I can't learn another word in this chat. I haven't changed the record.",
                    f'I could not interpret “{text}” with the current vocabulary.')
        self.pending_word = Pending(text, proposal.index)
        return (f'What does “{word}” mean here? I haven\'t changed the record.',
                f'I need the meaning of “{word}” in “{text}”')

    def _interpret(self, turn, query, p, text):
        if type(p) is OpenReport:
            if (type(p.speaker) is not int or p.speaker != -1
                    or self.speaker_binding is None or request(text) != turn):
                return None
            p = ReportReading(**vars(p))
        else:
            claim = interpret(turn, p, text)
            if not claim or not isinstance(p, ReportReading) or self.speaker_binding is None:
                return claim
        people = frozenset(owner for owner, _ in self.facts)
        choice = self.speaker_binding.classify(SpeakerInput(query, people))
        if type(choice) is not Speaker or type(choice.index) is not int:
            return None
        refined = replace(p, speaker=choice.index)
        claim = _addressed(turn, refined, text)
        # A role pointing at the substituted verb would give two different claims.
        if query is not turn and claim != _addressed(query, refined, text):
            return None
        return claim

    def _report(self, claim, p, extra):
        self.last = ReportDecision(claim, "withheld", tentative=p.tentative, possible=p.possible)
        verb = "thinks" if p.tentative else "said"
        modal = "might be" if p.possible else "is"
        subject = f"{claim.owner.capitalize()}'s {claim.name}"
        return (f"{claim.speaker.capitalize()} {verb} the limit for {subject} {modal} "
                f"{claim.amount} {claim.unit}. I haven't changed the record.", f'I used “{claim.text}”'+extra)

    def _participants(self, turn, p, text):
        invalid = ("I couldn't verify who was speaking and who was listening.",
                   "I haven't changed any capacity records.")
        if (type(p) is not Participants or type(p.listener) is not int
                or not 0 <= p.listener < len(turn.tokens)):
            return invalid
        reading = ReportReading("assert", "individual", "attributed", p.name, p.unit,
                                p.number, p.owner, p.speaker, tentative=False, possible=False)
        claim = _addressed(turn, reading, text)
        listener = turn.tokens[p.listener]
        if (not claim or not listener.isalpha() or listener in NUMERALS or len(listener) > 48
                or len({claim.name, claim.unit, claim.owner, claim.speaker, listener}) != 5):
            return invalid
        self.last = ParticipantDecision(claim, "withheld", tentative=False, possible=False,
                                        listener=listener)
        return (f"I read {claim.speaker.capitalize()} as the speaker and {listener.capitalize()} "
                f"as the listener. I linked {claim.amount} {claim.unit} to "
                f"{claim.owner.capitalize()}'s {claim.name}. "
                "I haven't changed the record.", f'I used “{text}”')

    def _resume(self, text, reply):
        # Only a newly accepted matching definition can consume this question.
        # Never send the pending message back through a path that can save a fact.
        pending = self.pending_word
        turn = request(pending.text)
        entry = self.words.entries.get(turn.tokens[pending.index])
        if not entry or entry.evidence != text:
            if self.words.full:
                self.pending_word = None
                return reply[0]+" My vocabulary is full. I left the earlier question unresolved.", reply[1]
            return reply
        self.pending_word = None
        query, match = self.words.lookup(turn)
        ready = query and match == (pending.index, entry) and not self.words.plural_conflict(turn.tokens)
        p = self.binding.classify(query) if ready else None
        claim = None
        if (isinstance(p, ReportReading)
                and pending.index not in (p.name, p.unit, p.number, p.owner, p.speaker)):
            claim = self._interpret(turn, query, p, pending.text)
        if not claim:
            return (reply[0]+" I couldn't verify the earlier report.",
                    reply[1]+f' I left “{pending.text}” unresolved.')
        message, basis = self._report(claim, p, f' You taught me “{entry.evidence}”')
        return reply[0]+" "+message, basis

    def reply(self, text, store, compare):
        self.last = None
        if self.words is not None:
            self.words.last = None
        turn = request(text)
        if turn is None:
            if self.words is not None:
                tokens = tokenize(text)
                if self.words.entries.keys() & set(tokens) or self.words.plural_conflict(tokens):
                    return ("I couldn't check that use of a new word.", "I haven't changed any capacity records.")
            return None
        query, match = turn, None
        if self.words is not None:
            previous = len(self.words.entries)
            reply = self.words.consider(turn, text, store)
            if reply is not None:
                if self.pending_word and len(self.words.entries) > previous:
                    return self._resume(text, reply)
                return reply
            conflict = self.words.plural_conflict(turn.tokens)
            if conflict:
                return (f"I already use “{conflict}” in reports. Can you choose a different name?",
                        f'I used “{self.words.entries[conflict].evidence}”')
            query, match = self.words.lookup(turn)
            if query is None:
                return ("I couldn't separate the new words in that report.",
                        "I haven't changed any capacity records.")
        # Explicit word lessons and their conflicts always take precedence.
        if not match and len(turn.quantities) == 1:
            if self.participants is not None:
                proposal = self.participants.classify(turn)
                if proposal is not None:
                    return self._participants(turn, proposal, text)
            if self.words is not None and self.gap_binding:
                question = self._ask_word(turn, text, store)
                if question:
                    return question
        p = self.binding.classify(query)
        extra = ""
        if match:
            position, entry = match
            if (not isinstance(p, Reading) or p.source != "attributed"
                    or position in (p.name, p.unit, p.number, p.owner, p.speaker)):
                return ("I couldn't verify who was reporting that limit.",
                        "I haven't changed any capacity records.")
            extra = f' You taught me “{entry.evidence}”'
        if p == "other":
            return None
        if p is None and self.words is not None and not turn.quantities:
            answer = store.rule_question(text, compare)
            if answer:
                return answer
        claim = self._interpret(turn, query, p, text)
        if not claim:
            return ("I couldn't tell which capacity you meant.",
                    "I haven't changed any capacity records.")
        key = claim.owner, claim.name
        subject = (f"{claim.owner.capitalize()}'s {claim.name}" if claim.owner
                   else f"a {claim.name} in general")

        def finish(status, message, value=None, evidence=None):
            self.last = Decision(claim, status, value, evidence)
            return message, f'I used “{evidence or text}”'+extra

        if isinstance(p, ReportReading):
            return self._report(claim, p, extra)
        if type(p) is NoteReading:
            amount = f"{claim.amount} {claim.unit}"
            message = (f"I read that as a count of {amount} in {subject}." if claim.act == "contents"
                       else f"I'll treat {amount} as a hypothetical limit for {subject}.")
            return finish("noted", message+" I haven't changed the capacity.")
        if claim.speaker or claim.act in ("deny", "uncertain"):
            who = claim.speaker.capitalize() if claim.speaker else "You"
            action = {"assert": "reported", "deny": "rejected", "uncertain": "questioned"}[claim.act]
            return finish("withheld", f"{who} {action} the limit of {claim.amount} {claim.unit} "
                          f"for {subject}. I haven't changed the record.")
        fact = self.facts.get(key)
        if fact and fact.unit == claim.unit:
            if isinstance(p, CheckAssertion) and fact.amount != claim.amount:
                self.disputes[key] = claim
            if key in self.disputes and claim.act in ("ask", "assert", "unresolved"):
                return self._clarify(claim, subject, fact, self.disputes[key])
        if claim.act == "unresolved":
            return finish("withheld", "I couldn't tell whether that was a correction. "
                          "I haven't changed the record.")
        if claim.act == "ask":
            if claim.owner is None:
                rec = store.records.get(claim.name)
                known = (rec.capacity, rec.source) if rec and rec.unit == claim.unit else None
            else:
                known = (fact.amount, fact.text) if fact and fact.unit == claim.unit else None
            if not known:
                return finish("unknown", f"I don't know the capacity of {subject}.")
            value, evidence = known
            return finish("answer", f"The capacity of {subject} is {value} {claim.unit}.",
                          value, evidence)
        if claim.owner is None:
            # Keep class definitions on the existing conflict-checked path.
            if claim.act == "assert":
                if getattr(store.objects, "requires_approval", False) is True:
                    return None
                proposal = Proposal("define", p.name, p.unit, p.number)
                before = store.records.get(claim.name)
                answer = store._single(text, compare, proposal, self.binding)
                if answer:
                    saved = before is None and claim.name in store.records
                    self.last = Decision(claim, "class" if saved else "conflict")
                    return answer
            return finish("conflict", "I couldn't change that definition.")
        if claim.act == "correct" and fact is None:
            return finish("unknown", f"I don't have an earlier capacity for {subject} to correct.")
        if fact and (fact.unit != claim.unit or
                     (claim.act != "correct" and fact.amount != claim.amount)):
            return finish("conflict", f"That conflicts with the capacity I have for {subject}. "
                          "I kept the original.", evidence=fact.text)
        if fact is None and len(self.facts) >= 64:
            return finish("full", "I can't record more individual capacities in this session.")
        if fact is None or claim.act == "correct":
            self.facts[key] = claim
            self.disputes.pop(key, None)
        current = self.facts[key]
        return finish("saved", f"I have {current.amount} {current.unit} as the capacity of {subject}.",
                      current.amount, current.text)
