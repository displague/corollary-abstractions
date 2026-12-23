"""ADR 0155. A comparison-only reader in the existing offline Chat session."""
from hashlib import sha256
import json

import deferred_fit as fit
from deferred_reader import scan, vote, SEEDS
from deferred_state import Frame
import grounded_edit
from quantity_chat import _quantity

FIT = "cf43cc00432a68bc9be8774a99a5b95b98e0bfb08024bb72ce20b9cf0529bb6e"
EXPANDED = "f6a3379596cc2f4aa5113ad181ada2e03efb4754a9bd13de364b9cc181839f32"


def readers(seed=None, expanded=False):
    ledger = "deferred_expanded.json" if expanded else "deferred_fit.json"
    raw = (fit.ROOT/ledger).read_text(encoding="utf8").encode()
    if sha256(raw).hexdigest() != (EXPANDED if expanded else FIT):
        raise ValueError("Changed deferred reader receipt")
    models = fit.load(fit.ROOT/("deferred-expanded" if expanded else "deferred-fits"), json.loads(raw))
    return models if seed is None else (models[SEEDS.index(seed)],)


def person(owner):
    return {"user": "your", "assistant": "my", "group": "the group's"}.get(
        owner, owner.removeprefix("name:").capitalize()+"'s")


class Problems(grounded_edit.Problems):
    frame = Frame()
    claim = None

    def interrupt(self):
        self.frame, self.claim = Frame(), None
        super().interrupt()

    def reply(self, raw, **kwargs):
        self.claim = None
        if self.original.problem is None:
            line = scan(raw, self.frame.units)
            if line and (self.frame.history or len(line.numbers) >= 2):
                read = vote(self.session.pointers, line, self.session.constrained)
                self.session.path["deferred"] = read.kind
                result = self.process(line, read)
                if result:
                    return result
        answer = super().reply(raw, **kwargs)
        if self.original.problem is not None:
            self.frame = Frame()
        return answer

    def process(self, line, read):
        known = set(self.frame.units).intersection(line.words)
        if read.kind == "ask" and known:
            selected = known if len(known) == 1 else known.intersection(line.words[i] for i in read.units)
            if len(selected) != 1:
                return "Which quantity should I calculate?", "I need one unambiguous unit."
            wanted, = selected
            claim = self.frame.answer(read.target, wanted)
            if claim is None:
                return (f"What amount should I use for {person(read.target)} share?",
                        "I couldn't link the requested amount to the other side of the rate.")
            self.claim = claim
            amount = dict(self.frame.observations)[read.target]
            terms = {q.address: q for q in self.frame.terms}
            left, right = terms[claim.output], terms[claim.divisor]
            return (f"I get {_quantity(claim.value, wanted)} from "
                    f"{amount.value} × {left.value} ÷ {right.value}.",
                    f"I used {person(read.target)} {amount.value} {amount.unit} from message "
                    f"{amount.address.turn} and the relationship in message {left.address.turn}. "
                    f"As a check, {claim.value} × {right.value} = {amount.value} × {left.value}.")

        before = self.frame
        next_frame = before.proposed(line, read, self.turn)
        if next_frame is None:
            if known and line.numbers:
                return ("Can you clarify which quantity belongs to whom?",
                        "I couldn't confirm that change. I kept the earlier quantities.")
            return None
        self.frame = next_frame
        if before.history != self.frame.history:
            a, b = self.frame.terms
            return (f"I'll use {a.value} {a.unit} for every {b.value} {b.unit}.",
                    "I kept both sides of the relationship for this chat.")
        new = self.frame.observations[len(before.observations):]
        text = " and ".join(f"{person(owner)} share as {q.value} {q.unit}" for owner, q in new)
        return "I have "+text+".", "I kept the amount and the message it came from."


class Trial(grounded_edit.Trial):
    def __init__(self, policy, seed=None, constrained=True, expanded=False):
        self.constrained = constrained
        self.pointers = readers(seed, expanded)
        super().__init__(policy)

    def reply(self, text):
        self.problems.claim = None
        return super().reply(text)

    def _clear(self):
        super()._clear()
        self.problems = Problems(self.problems.original, self)
