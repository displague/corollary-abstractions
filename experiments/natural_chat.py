"""Inspect two interpretations, then execute a single agreed or accepted plan."""

from __future__ import annotations

from fractions import Fraction
import re

import natural_language as language
import natural_rules
from entity_state import Episode
from scale_chat import Session, calculate, describe
from scale_reader import Clarify, Reading, VERBS


HELP = """Ask how a change affects a result. I can work with 20 formulas.
  I ran twice as far and took 50% more time. How did my average speed change?
  Actually, make the time 25% longer.
  Scratch the change to time.
  Why is that?
  Would that also work for density?
  If the radius grows by a third, how much bigger is the area of a circle?
Follow-ups edit the last example. Multipliers refer to the original amounts.
Use 'laws' to see the formulas, 'compare' to toggle both readings, 'reset' to
start fresh, or 'quit' to leave."""


def plan(reading):
    changes = ", ".join(f"{k} × {v}" for k, v in reading.changes.items())
    return f"{reading.output} from {changes}"


def describe_change(steps):
    factor = steps[-1].factor
    answer = describe(steps)
    if factor != 1:
        delta = 100 * abs(factor - 1)
        percent = str(delta) if delta.denominator == 1 else f"about {float(delta):.3g}"
        answer += f" That's {percent}% {'more' if factor > 1 else 'less'}."
    return answer


RETAIN = re.compile(r"\b(?:keep|keeping) (?:that|the) (longer|shorter|new|revised) ([a-z ]+)")
RESET_INPUTS = re.compile(r"\b(?:start over|new scenario|from scratch|(?:everything|all) else "
                          r"(?:fixed|the same|constant|unchanged)|all other inputs fixed)\b")


def retain_revision(text, last, lexicon):
    """Keep an explicit earlier value separate from implicit edit defaults."""
    match = RETAIN.search(text)
    if not match:
        return text, None
    direction, phrase = match.groups()
    name = lexicon.get(phrase.strip(), language.ALIASES.get(phrase.strip()))
    if not last or name not in last.changes:
        raise Clarify("Which previous change should I keep?")
    factor = last.changes[name]
    if (direction == "longer" and factor <= 1) or (direction == "shorter" and factor >= 1):
        raise Clarify(f"The previous factor for {name} was {factor}. What should it be?")
    before, after = text[:match.start()], text[match.end():]
    # Only detach a standalone reminder. An embedded phrase can be negated
    # ("no longer keeping ...") or otherwise qualified by its surroundings.
    leading = not before and after.startswith(", ")
    trailing = not after and before.endswith(", ")
    if RESET_INPUTS.search(text) or RETAIN.search(after) or not (leading or trailing):
        raise Clarify(f"Should I keep the previous change to {name}?")
    return (before or after).strip(" ,"), name


def edit_text(text, last):
    """Expand only unambiguous ellipses. Avoid silently picking one of two inputs."""
    if not last:
        return text
    if re.match(r"^(?:actually[, ]+|sorry[, ]+|no[, ]+|i meant |make that |change that to )", text):
        text = re.sub(r"^(?:(?:actually|no|sorry|i meant|make that|change that to)[ ,]+)+", "", text)
        candidates = {**language.ALIASES, **{key: key for key in last.changes}}
        if not any(re.search(rf"\b{re.escape(k)}\b", text) for k in candidates):
            if re.fullmatch(r"(?:double|triple|halve|quadruple)(?: it| that)?|"
                            r"(?:\d+(?:\.\d+)?(?:% (?:more|less)| times|x))", text):
                if len(last.changes) != 1:
                    if not last.changes:
                        raise Clarify("Which input should change?")
                    raise Clarify(f"Which input do you mean, {' or '.join(last.changes)}?")
                text = text + " " + next(iter(last.changes))
    # A contrast with the previous percentage supplies no second change.
    text = re.sub(r"(%(?: (?:more|less) \w+)?) instead of \d+(?:\.\d+)?%$", r"\1", text)
    for name in last.changes:
        repeated = re.search(rf"\b(?:the )?same (doubled|halved|tripled|quadrupled) {name}\b", text)
        if repeated:
            if VERBS[repeated[1]][1] != last.changes[name]:
                raise Clarify(f"The previous factor for {name} was {last.changes[name]}. What should it be?")
            text = text[:repeated.start()] + name + " " + repeated[1] + text[repeated.end():]
            text = re.sub(r" instead$", "", text)
        text = re.sub(rf"\bkeep (?:the )?{name} (doubled|halved|tripled)\b", rf"{name} \1", text)
    return text


UNDO = re.compile(
    r"(?:(?:actually|no|sorry|wait|on second thought|oh|oops|my bad|hang on)[ ,]+)*"
    r"(?:(?:can|could|would) (?:you|we|i) |please |what if (?:i|we) )?"
    r"(?:(?P<verb>undo|scratch|drop|ignore|forget|retract|cancel|take back|leave out|never mind(?: about)?) "
    r"(?:(?:the |that |my )?(?:change (?:to|in)|part about|bit about|(?P<direction>increase|decrease) in) )?"
    r"(?P<undo>.+?)|(?:leave|put|keep) (?P<restore>.+?) "
    r"(?:as it was|back (?:as it was|to normal|to its original value)|at its original value|alone)"
    r"|(?:keep|go back to|use) (?:the )?original (?P<original>.+?))"
    r"(?: and leave (?:it|that) as it was)?(?:,? (?:please|after all))?$"
)
UNSPECIFIED = re.compile(
    r"\b(?:only (?:one (?:thing|change|of)|meant to change one)|one of (?:those|them|these) "
    r"(?:held constant|alone|unchanged|fixed)|one of (?:those|these|the) "
    r"(?:changes|increases|decreases) (?:shouldn't|should not|was wrong|is wrong))\b"
)
UNCHANGED = re.compile(
    r"(?:(?:actually|sorry|wait|oops|no)[ ,]+)*(?:the |my |its )?(.+?) "
    r"(?:hasn't changed|has not changed|(?:stays|remains|is) (?:the same|unchanged|fixed))"
)
ONLY_CHANGED = re.compile(
    r"(?:(?:actually|sorry|wait|oops|no)[ ,]+)*only (?:the |my )?(.+?) (?:changed|changes)"
    r"(?:[.?!] (?:what (?:fraction|result) do i get(?: now)?|what happens now))?"
)


class Conversation(Session):
    def __init__(self, model, *, compare=False, assist=False, recover=True):
        super().__init__(model)
        self.compare = compare
        self.assist = assist
        self.recover = recover
        self.last = None
        self.partial = None
        self.options = {}
        self.episode = Episode()
        self.awaiting_withdrawal = False
        self.carry_proposal = False

    def interrupt(self):
        """Expire a clarification when the next turn belongs to another topic."""
        self.partial = self.pending = None
        self.options = {}
        self.awaiting_withdrawal = self.carry_proposal = False

    def _readers(self):
        yield "Rules", natural_rules.bind
        if self.model is not None:
            yield "Tiny", self.model.bind

    def _accept(self, reading, *, carry=False, restored=False):
        self.steps = calculate(reading, self.library)
        if not carry or not self.last or self.last.output != reading.output:
            self.episode = Episode()
        self.episode.accept({} if restored else reading.changes)
        self.last = Reading(reading.output, {}) if restored else reading
        return describe_change(self.steps)

    def _ask_which(self):
        self.awaiting_withdrawal = True
        return f"Which change should I undo, {' or '.join(self.episode.named)}?"

    def _withdraw(self, phrase, *, explicit=False, direction=None, rest=None):
        active = self.episode.named
        if not active:
            return "Which change should I undo? Please give me the starting question."
        phrase = re.sub(r"^(?:the|my|that|our|its) ", "", phrase)
        name = self.lexicon.get(phrase, language.ALIASES.get(phrase))
        if name is None and not direction:
            amount = re.fullmatch(r"(doubling|tripling|quadrupling|halving)(?: (?:it|that|part))?", phrase)
            if amount:
                matches = [k for k, value in active.items() if value == VERBS[amount[1]][1]]
                if len(matches) == 1 and not explicit:
                    name = matches[0]
            qualified = re.fullmatch(r"(?:(extra) (.+)|(.+) going (up|down))", phrase)
            if qualified:
                key = qualified[2] or qualified[3]
                name = self.lexicon.get(key, language.ALIASES.get(key))
                direction = "decrease" if qualified[4] == "down" else "increase"
        if (not explicit and not direction and name is None and len(active) == 1
                and phrase in {"it", "that", "change", "one"}):
            name = next(iter(active))
        if name not in active:
            return self._ask_which()
        if direction and (active[name] == 1 or (direction == "increase") != (active[name] > 1)):
            return f"The factor for {name} was {active[name]}. " + self._ask_which()
        ref = self.episode.resolve(name)
        remaining = self.episode.preview_withdrawal(ref)
        if rest:
            # A second instruction is safe to treat as a restatement only
            # when both readers independently recover the entire remainder.
            try:
                q = language.scan(rest, self.lexicon, self.library, self.last.output)
                if self.model is None:
                    return "Which changes should apply? Please give the final multipliers."
                for _, policy in self._readers():
                    plan = q.reading(policy(q.tokens))
                    if plan.output != self.last.output or plan.changes != remaining:
                        return "Which changes should apply? Please give the final multipliers."
            except Clarify:
                return "Which changes should apply? Please give the final multipliers."
        # The calculator needs an explicit identity factor when no changes remain.
        result = self._accept(Reading(self.last.output, remaining or {name: Fraction(1)}),
                              carry=True, restored=not remaining)
        prefix = "Explicit correction — " if self.compare else ""
        return f"{prefix}Removed the change to {name}. {result}"

    def _proposal(self, question, policy, edit, replace, retained):
        reading = question.reading(policy(question.tokens))
        if self.last and self.last.output == reading.output and edit:
            # Explicitly holding a previously changed input removes its change.
            held = question.mentioned - reading.changes.keys()
            changes = {k: v for k, v in self.last.changes.items() if k not in held}
            if replace and held.isdisjoint(self.last.changes) and reading.changes.keys().isdisjoint(changes):
                if len(changes) > 1:
                    raise Clarify("Which earlier change should I replace?")
                changes.clear()
            changes.update(reading.changes)
            reading = Reading(reading.output, changes)
        if retained:
            reading = Reading(reading.output, {retained: self.last.changes[retained], **reading.changes})
        calculate(reading, self.library)
        return reading

    def _clarify(self, text, message):
        if not self.assist or self.partial or re.search(
            r"\b(?:either|or|maybe|unknown|unspecified|undecided|unclear|forgot|whether|conflict)\b", text
        ):
            return message
        from scale_assist import propose
        try:
            offered = propose(text, self.library, self.last)
            calculate(offered, self.library)
        except Clarify as error:
            return f"{message}\nLocal assistant — {error}"
        self.pending = offered
        return (f"{message}\nLocal assistant (Qwen) suggests {plan(offered)}. "
                "Use that with everything else fixed? (yes/no)")

    def _ask(self, text):
        original = text
        previous = self.last.output if self.last else None
        shared = "Shared language step — " if self.compare else ""
        try:
            text, retained = retain_revision(text, self.last, self.lexicon)
        except Clarify as error:
            return shared + str(error)
        try:
            text = edit_text(text, self.last)
            q = language.scan(text, self.lexicon, self.library, previous)
        except Clarify as error:
            if retained:
                return shared + str(error)
            if isinstance(error, language.MissingResult):
                self.partial = original
            return self._clarify(original, shared + str(error))
        if retained and (q.output != previous or retained in q.mentioned):
            return shared + f"Which changes should apply, including the factor for {retained}?"

        edit = q.inherited or re.search(r"\b(also|too|as well|actually|instead|make that)\b", original)
        if re.search(r"\bonly\b", original) or RESET_INPUTS.search(original):
            edit = False
        replace = re.search(r"\b(?:instead|i meant|rather than)\b", original) and not re.search(
            r"\b(?:also|too|as well)\b", original)

        readings, reasons, lines = {}, [], []
        for label, policy in self._readers():
            try:
                reading = self._proposal(q, policy, edit, replace, retained)
            except Clarify as error:
                reasons.append(str(error))
                lines.append(f"{label} — ask. {error}")
            else:
                readings[label.lower()] = reading
                lines.append(f"{label} — {plan(reading)}")
        if self.model is None:
            lines.append("Tiny unavailable. Using rules alone.")
        comparison = "\n".join(lines) + "\n" if self.compare else ""
        if not readings:
            message = comparison.rstrip() if self.compare else reasons[0]
            return message if retained else self._clarify(original, message)
        if self.model is None:
            return comparison + self._accept(readings["rules"], carry=bool(edit))
        if len(readings) == 1:
            self.carry_proposal = bool(edit)
            label, self.pending = next(iter(readings.items()))
            return (comparison + f"Only {label} proposed {plan(self.pending)}. "
                    "Use that with everything else fixed? (yes/no)")
        if readings["rules"] != readings["tiny"]:
            self.carry_proposal = bool(edit)
            self.options = readings
            return "\n".join(lines) + "\nWhich reading should I use? (rules/tiny/neither)"
        return comparison + self._accept(readings["rules"], carry=bool(edit))

    def reply(self, text: str) -> str:
        text = " ".join(text.casefold().replace("’", "'").strip().rstrip(" .?!").split())
        pending, self.pending = self.pending, None
        partial, self.partial = self.partial, None
        options, self.options = self.options, {}
        withdrawing, self.awaiting_withdrawal = self.awaiting_withdrawal, False
        carry, self.carry_proposal = self.carry_proposal, False
        if text in {"yes", "y", "yeah", "correct", "that's right", "no", "n", "neither"}:
            if text in {"no", "n", "neither"} and (pending or options or partial or withdrawing):
                return "Discarded. The last accepted answer is unchanged."
            return self._accept(pending, carry=carry) if pending else "There is no pending yes/no question."
        if text in options:
            return self._accept(options[text], carry=carry)
        if text in {"reset", "start over", "clear", "forget everything"}:
            self.__init__(self.model, compare=self.compare, assist=self.assist, recover=self.recover)
            return "Cleared the previous question and custom names."
        if text in {"help", "hi", "hello", "what can you do", "what can i ask", ""}:
            return HELP
        if text == "compare":
            self.compare = not self.compare
            return "Comparison " + ("on." if self.compare else "off.")
        if text in {"laws", "formulas", "what formulas do you know"}:
            return super().reply("laws")
        if re.fullmatch(r"(?:why(?: is that| so)?|(?:can you )?explain(?: that| it)?|"
                        r"show (?:me )?(?:your work|the math)|how did you get (?:that|there))", text):
            return super().reply("why")
        if text.startswith("call "):
            if not re.fullmatch(r"call (?:the )?(.+) ([a-z]{2,32})", text):
                return "Use a known quantity and a fresh one-word name."
            alias = text.split()[-1]
            if alias in language.CUE or alias in language.EXTRA or alias in language.ALIASES or alias in {
                "compare", "tiny", "rules", "neither", "clear", "formulas", "hello", "yeah",
            }:
                return "Use a known quantity and a fresh one-word name."
            return super().reply(text)

        output = self.lexicon.get(re.sub(r"^(?:the |i mean |i meant )| please$", "", text))
        if partial and output in self.library:
            return self._ask(f"{partial}. What happens to {output}?")
        if withdrawing:
            named = re.sub(r"^(?:i mean |i meant )?(?:the )?|,? please$", "", text)
            if named in self.lexicon or named in language.ALIASES:
                return self._withdraw(named, explicit=True)
        undo = UNDO.fullmatch(text)
        if undo:
            phrase = undo["undo"] or undo["restore"] or undo["original"]
            if undo["verb"] == "drop" and re.search(r"\b(?:by|to|from)\b|\d", phrase):
                return self._ask(text)
            parts = re.split(r"[.?!]\s+", phrase, maxsplit=1)
            if len(parts) == 2 and undo["verb"] is None:
                return self._ask_which() if self.episode.named else "Which inputs should change?"
            return self._withdraw(parts[0], explicit=bool(pending or options or partial or withdrawing),
                                  direction=undo["direction"], rest=parts[1] if len(parts) == 2 else None)
        stable = UNCHANGED.fullmatch(text)
        if stable and stable[1] in self.episode.named:
            return self._withdraw(stable[1])
        only = ONLY_CHANGED.fullmatch(text)
        if only and len(self.episode.named) == 2 and only[1] in self.episode.named:
            other, = self.episode.named.keys() - {only[1]}
            return self._withdraw(other)
        if self.episode.named and UNSPECIFIED.search(text):
            # Only an affirmative, single-clause instruction can supply its
            # own target. A repeated amount might be the rejected change.
            if (not re.fullmatch(r"(?:change only one thing[:,] |what .+ if only one thing changes and )"
                                 r"[^.?!]+", text) or re.search(
                    r"[.?!]|\b(?:wrong|mistake|shouldn't|should not|undo|remove|retract|cancel|"
                    r"scratch|forget|ignore|instead|don't|not|never|except|actually|meant)\b", text)):
                return self._ask_which()
            try:
                q = language.scan(text, self.lexicon, self.library, self.last.output)
            except Clarify:
                return self._ask_which()
            if len(q.factors) != 1 or len(set(q.names.values())) != 1:
                return self._ask_which()
        hold = re.fullmatch(r"(?:actually[, ]+)?(?:keep|leave|hold) (?:the )?(.+?) "
                            r"(?:fixed|constant|unchanged|the same|alone)(?: instead)?", text)
        if hold and self.last:
            key = self.lexicon.get(hold[1])
            if key in self.last.changes:
                return self._withdraw(hold[1])
        transfer = re.fullmatch(
            r"(?:(?:does|would|will) (?:that|this|the same thing) (?:also )?"
            r"(?:transfer to|apply to|work for)|what about|how about) (?:the )?(.+?)(?: too)?", text)
        if transfer and self.lexicon.get(transfer[1]) in self.library:
            if self.last and not self.last.changes:
                return "There are no changes to transfer. What should change?"
            before = self.steps
            answer = super().reply("what about " + transfer[1])
            if self.steps is not before:
                step = self.steps[-1]
                self.last = Reading(step.law.output, step.changes)
                self.episode = Episode()
                self.episode.accept(step.changes)
            return answer
        before = self.last
        active = self.episode.named
        fresh = not (withdrawing or pending or options or partial)
        eligible = False
        if len(active) == 2:
            question, name, eligible = self._scope(text, active)
            if eligible and not (question or name):
                name = self._repeated_change(text, active)
            if question:
                return question
            if name:
                if not fresh:
                    return self._ask_which()
                return self._preview(name, "Which change should I undo?")
        response = self._ask(text)
        if (self.recover and before is not None and self.last is before
                and fresh and not (self.pending or self.options or self.partial)
                and len(active) == 2 and eligible and not RETAIN.search(text)):
            return self._recover_edit(text, response)
        return response

    def _scope(self, text, active):
        from revision_scope import inspect, eligible
        if not eligible(text, self.lexicon, self.library, self.last.output, active):
            return None, None, False
        question, name = inspect(text, active, self.lexicon)
        return question, name, True

    def _repeated_change(self, text, active):
        # "Just" may restrict the set of changes. Silently carrying both
        # would simply repeat the answer the speaker is asking to revise.
        hit = re.fullmatch(
            r"(?:what if|how about if|suppose|say) (?:i |we |you )?just "
            r"(double|doubled|triple|tripled|halve|halved|quadruple|quadrupled) (?:the )?(.+)", text)
        if hit:
            key = self.lexicon.get(hit[2], language.ALIASES.get(hit[2]))
            if key in active and active[key] == VERBS[hit[1]][1]:
                other, = active.keys() - {key}
                return other
        return None

    def _recover_edit(self, text, original):
        """After a decline, offer at most one subtraction from the accepted map."""
        from revision_cues import encode, rule
        active = self.episode.named
        cues = encode(text, active, self.lexicon)
        if not set(cues) & {"same", "back", "undo", "only"}:
            return original
        if re.search(r"\b(?:why|explain|different|rather|conflict|except|unless|instead|neither|"
                     r"what was|how much|what is|what's|tell me|remind me)\b", text):
            return original
        role = rule(cues)
        if role is None:
            return original
        return self._preview(list(active)["ab".index(role)], original)

    def _preview(self, name, original):
        remaining = self.episode.preview_withdrawal(self.episode.resolve(name))
        proposed = Reading(self.last.output, remaining)
        try:
            calculate(proposed, self.library)
        except Clarify:
            return original
        self.pending = proposed
        self.carry_proposal = True
        label = "Correction rule — " if self.compare else ""
        other, = remaining
        return (f"{label}Should I put {name} back to its original value and keep "
                f"{other} at {remaining[other]} times its original value? (yes/no)")
