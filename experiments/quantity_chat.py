"""The retired word-problem session, kept for the studies built on it (ADR 0234).

Chat does not use it. The shared Rust session answers word problems.
"""

from __future__ import annotations

import pickle

from quantity_literals import Problem, parse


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

    def reply(self, raw, *, compare, local, history, context):
        text = parse(raw)
        p = self.problem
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
        if reading[0] == "pass":
            return None
        if reading[0] == "new":
            new = Problem(text, reading, target)
            self.source = text.unit(new.source)
            self.output = text.unit(new.target)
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
        if compare:
                response += "\nTiny — no agreed reading."
        elif compare:
            response += f"\nTiny — {label}. All three readers agreed on that interpretation."
        self.problem = new
        self.share = None
        return response, basis
