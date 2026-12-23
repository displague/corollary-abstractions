"""Isolated word problems, separate from reports and from imagined portions."""

from __future__ import annotations

import pickle

from quantity_literals import Problem, parse
import local_imagination
import local_quantities


def _same(a, b):
    if not a or not b:
        return False
    left, right = a.casefold().split(), b.casefold().split()
    left[-1], right[-1] = left[-1].removesuffix("s"), right[-1].removesuffix("s")
    n = min(len(left), len(right))
    return left[-n:] == right[-n:]


def _named(text, unit):
    start = text.positions[0]+1
    return any(_same(" ".join(text.words[start:start+n]), unit)
               for n in range(1, len(unit.split())+1))


def _quantity(n, unit):
    # Only the display form changes. Keep the literal unit in memory.
    if 0 < n <= 1 and unit.endswith("s") and not unit.endswith(("ss", "us", "is")):
        unit = unit[:-1]
    return f"{n} {unit}".strip()


class Session:
    def __init__(self, results):
        self.directory = results / "quantity-identity"
        self.opening = None  # Only the qualified ordinary prompt supplies a constraint.
        self.models = None
        self.native = None
        self.links = []
        self.problem = self.share = None
        self.source = self.output = ""
        self.status = "on demand" if self.directory.is_dir() else "no checkpoints"

    def interrupt(self):
        self.problem = self.share = None
        self.source = self.output = ""

    def _models(self):
        if self.status == "on demand":
            try:
                import quantity_reader as qr
                self.models = [qr.load(self.directory / f"mixed-{s}.pt") for s in qr.SEEDS]
                if any(self.directory.glob("links-*.pt")):
                    import quantity_links
                    self.links = [quantity_links.load_link(self.directory, s) for s in qr.SEEDS]
                self.status = "loaded"
            except (ImportError, OSError, RuntimeError, KeyError, TypeError, IndexError,
                    ValueError, AttributeError, EOFError, pickle.UnpicklingError):
                self.status = "unavailable"
                self.models = None
            if self.models:
                try:
                    import quantity_native
                except ImportError:
                    self.native = None
                else:
                    self.native = quantity_native.select(self.models)
        return self.models

    def summary(self):
        problem = self.problem
        text = problem.text
        total, expression = problem.compute()
        return (f"Whole input {text.values[problem.source]} {self.source}. "
                f"Whole output {total} {self.output}. Calculation {expression}.")

    def _portion(self, action, text):
        """The model supplies intent, never the numerical answer or a user fact."""
        p = self.problem
        unit = self.source
        total = p.text.values[p.source]
        if action.kind == "calculate" and text is not None:
            return None
        if action.kind in {"choose", "assume"}:
            if (not _same(unit, action.unit) or not 0 < action.amount <= total
                    or (action.kind == "assume" and (not text or text.values != (action.amount,)
                        or not _named(text, unit)))
                    or (action.kind == "choose" and text is not None)):
                return None
            self.share = (action.amount, unit)
            if action.kind == "choose":
                return (f"I'd take {_quantity(action.amount, unit)}.",
                        "That's an imagined choice. It doesn't change the full amount.")
        if not self.share:
            return None
        amount, unit = self.share
        result, expression = p.compute(amount)
        output = self.output
        share = _quantity(amount, unit)
        return (f"For my share of {share}, that works out to {_quantity(result, output)}.",
                f"I used {expression} = {_quantity(result, output)}. The total stays at {total} {unit}.")

    def reply(self, raw, *, compare, local, history, context):
        text = parse(raw)
        p = self.problem
        if local and text and (len(text.values) == 2 or (p and len(text.values) > 2)):
            action = local_imagination.alternatives(raw, text, self.summary() if p else "")
            if action is None:
                return None
            if action.kind == "talk":
                return None
            if action.kind == "option":
                if p:
                    mentioned = any(_same(w, self.source) for w in text.words)
                    if (not mentioned or (action.unit and not _same(action.unit, self.source))
                            or action.amount > p.text.values[p.source]):
                        return ("Are those options for a different example? I kept the previous amounts.",
                                "I couldn't match an offered amount and unit to the current total.")
                    self.share = action.amount, self.source
                    return (f"I'd go for {_quantity(action.amount, self.source)}.",
                            "That's my choice from the options you offered.")
                return f"I'd pick {action.amount}.", "That's a hypothetical choice."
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
        if not text or (not p and len(text.values) < 2):
            return None

        reading, target = ("pass",), -1
        if self._models():
            from quantity_reader import consensus
            prior = p.text if p else None
            reading, target = (self.native.consensus(text, prior) if self.native is not None
                               else consensus(self.models, text, prior))
            if reading[0] == "edit" and any(link.select(text, p.text) != reading for link in self.links):
                return ("Which number did you want to replace?",
                        "The readers disagreed about the correction. I kept the earlier calculation.")
        local_reading = None
        before = reading, target
        if local and len(text.values) == 3 and reading[0] != "edit":
            local_reading = local_quantities.interpret(raw, text)
            if local_reading:
                reading, target = local_reading.program, local_reading.target
        if reading[0] == "pass":
            return None
        if reading[0] == "new":
            if self.opening is not None and (
                    self.opening[:2] != [target, list(text.values)]
                    or list(reading[1:]) not in self.opening[2]):
                return None
            new = Problem(text, reading, target)
            self.source = local_reading.source_name if local_reading else text.unit(new.source)
            self.output = local_reading.target_name if local_reading else text.unit(new.target)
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
            previous_name = (self.output if slot == p.target else self.source if slot == p.source else unit)
            if " " in previous_name and supplied == previous_name.split()[0]:
                start = text.positions[value]+1
                span = text.words[start:start+len(previous_name.split())]
                if " ".join(span) != previous_name:
                    return ("Do you mean the same item as before?", "The unit description changed.")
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
        unit = self.output
        basis = f"I read that as {expression} = {_quantity(answer, unit)}."
        response = f"I get {_quantity(answer, unit)} from {expression}."
        if local_reading and before != (reading, target):
            response = (f"Local reading · For {text.values[new.source]} {self.source}, "
                        f"I get {_quantity(answer, unit)} from {expression}.")
            if before[0][0] != "pass":
                response += "\nThe tiny readers interpreted the question differently."
            elif compare:
                response += "\nTiny — no agreed reading."
        elif compare:
            response += f"\nTiny — {label}. All three readers agreed on that interpretation."
            if local_reading:
                response += " The local reader supplied the units."
        self.problem = new
        self.share = None
        return response, basis
