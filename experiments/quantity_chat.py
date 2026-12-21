"""Isolated word problems, separate from reports and from imagined portions."""

from __future__ import annotations

import pickle

from quantity_literals import parse
import local_imagination


def _same(a, b):
    return bool(a and b and a.casefold().rstrip("s") == b.casefold().rstrip("s"))


def _quantity(n, unit):
    # Only the display form changes. Keep the literal unit in memory.
    if n == 1 and unit.endswith("s") and not unit.endswith(("ss", "us", "is")):
        unit = unit[:-1]
    return f"{n} {unit}".strip()


class Session:
    def __init__(self, results):
        self.directory = results / "quantity-identity"
        self.models = None
        self.problem = self.share = None
        self.status = "on demand" if self.directory.is_dir() else "no checkpoints"

    def interrupt(self):
        self.problem = self.share = None

    def _models(self):
        if self.status == "on demand":
            try:
                import quantity_reader as qr
                self.models = [qr.load(self.directory / f"mixed-{s}.pt") for s in qr.SEEDS]
                self.status = "loaded"
            except (ImportError, OSError, RuntimeError, KeyError, TypeError, IndexError,
                    ValueError, AttributeError, EOFError, pickle.UnpicklingError):
                self.status = "unavailable"
        return self.models

    def summary(self):
        problem = self.problem
        text = problem.text
        total, expression = problem.compute()
        return (f"Whole input {text.values[problem.source]} {text.unit(problem.source)}. "
                f"Whole output {total} {text.unit(problem.target)}. Calculation {expression}.")

    def _portion(self, action, text):
        """The model supplies intent, never the numerical answer or a user fact."""
        p = self.problem
        unit = p.text.unit(p.source)
        total = p.text.values[p.source]
        if action.kind == "calculate" and text is not None:
            return None
        if action.kind in {"choose", "assume"}:
            if (not _same(unit, action.unit) or not 0 < action.amount <= total
                    or (action.kind == "assume" and (not text or text.values != (action.amount,)
                        or not _same(unit, text.unit(0))))
                    or (action.kind == "choose" and text is not None)):
                return None
            self.share = (action.amount, unit)
        if not self.share:
            return None
        amount, unit = self.share
        result, expression = p.compute(amount)
        output = p.text.unit(p.target)
        share = _quantity(amount, unit)
        phrase = (f"I'd take {share}." if action.kind == "choose"
                  else f"For my hypothetical share of {share},")
        answer = f"{phrase} " + ("That" if action.kind == "choose" else "that")
        return (f"{answer} works out to {_quantity(result, output)}.",
                f"I used {expression} = {_quantity(result, output)}. The total stays at {total} {unit}.")

    def reply(self, raw, *, compare, local, history, context):
        text = parse(raw)
        p = self.problem
        if p and local and (not text or len(text.values) == 1):
            action = local_imagination.respond(raw, history, context, self.summary(), self.share)
            if text and action is None:
                return ("Is that a change to the whole or a separate share?",
                        "I couldn't verify which quantity to change. I kept both.")
            if action and action.kind == "talk":
                return "Local · " + action.reply, "That's an unverified reply from the local language model."
            if action and action.kind in {"choose", "assume", "calculate"}:
                answer = self._portion(action, text)
                if answer:
                    return answer
                return ("How much of the original quantity should I use for my share?",
                        "I couldn't verify a separate share. I kept the original example.")
        if not text or (not p and len(text.values) < 2) or not self._models():
            return None

        import quantity_reader as qr
        reading, target = qr.consensus(self.models, text, p.text if p else None)
        if reading == qr.PASS:
            return None
        if reading[0] == "new":
            new = qr.Problem(text, reading, target)
            label = "new question"
        else:
            _, slot, value = reading
            old = p.text
            unit = old.unit(slot)
            references = [v for i, v in enumerate(text.values) if i != value]
            restated = (text.words == old.words and value == slot
                        and references == [v for i, v in enumerate(old.values) if i != slot])
            if references and not restated and references != [old.values[slot]]:
                return "Which original value should I change?", "The stated values differ from the plan."
            supplied = text.unit(value)
            if (not _same(supplied, unit)
                    and any(_same(supplied, old.unit(i)) for i in range(len(old.values)))):
                return "Which quantity did you mean?", "The proposed units disagree. I kept the original values."
            if (not unit or sum(_same(unit, old.unit(i)) for i in range(len(old.values))) > 1):
                # A repeated unit is ambiguous unless another quantity in
                # the correction identifies the exact previous mention.
                if (not restated and
                        (references != [old.values[slot]] or old.values.count(old.values[slot]) != 1)):
                    return ("Which original number should I replace?", "I kept the original quantities.")
            number = text.values[value]
            if reading[1] == p.program[3] and not number:
                return "I can't divide by zero. Which number did you mean?", "I kept the original quantities."
            new = p.edited(slot, number)
            label = f"correction {old.values[slot]} → {number}"

        answer, expression = new.compute()
        unit = new.text.unit(new.target)
        basis = f"I read that as {expression} = {_quantity(answer, unit)}."
        response = f"I get {_quantity(answer, unit)} from {expression}."
        if compare:
            response += f"\nTiny — {label}. All three readers agreed on that interpretation."
        self.problem = new
        self.share = None
        return response, basis
