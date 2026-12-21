"""Revisable rate examples, with no authority to edit a person's activity log."""

from dataclasses import dataclass, replace
from fractions import Fraction
import re

if __package__:
    from . import quantity_memory as terms
    from .quantity_memory import Rate, Span, _EDIT, _NUMBERS, _VERBS, _amounts, _time, _value, total
else:
    import quantity_memory as terms
    from quantity_memory import Rate, Span, _EDIT, _NUMBERS, _VERBS, _amounts, _time, _value, total


_ORDINALS = dict(zip(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth".split(),
    range(1, 13),
))
_ORDINALS["other"] = 2
_EVERY = re.compile(
    r"(?:(?:take|took|taking|have|had|having) (?:a )?(?:full )?(?:break|day off|rest|rest day)|"
    r"rest|rested|resting|skip|skipped|skipping|stop|stopped) (?:once |on )?every (?:(\w+) )?days?"
    r"|(?:take |took |taking |have |had )?every (?:(\w+) )?day off")
_UNDO = re.compile(r"^(?:scratch that|forget that|undo(?: that| the last change)?|"
                   r"cancel that|never mind)(?:$|[.,!;: ]+)")
_LEAD = re.compile(r"^(?:(?:ok(?:ay)?|and|then|actually|sorry|instead|now|but|so)[.,!;: ]+)+")
_IF = re.compile(r"^(?:what (?:happens )?if|how about if|what about|how about|if|suppose|say) ")
_TAIL = re.compile(r"[, .]+(how (?:far|much|many) .+|what would (?:that|my total) be)$")
_ACTION = re.compile(
    rf"^(?:(?:i|we) )?(?:also |only |just )?(?:(?P<verb>{'|'.join(_VERBS)}|travel|travelled|"
    r"traveled|go|went) )?(?:also |only |just )?")
_FACTOR = r"(half|twice|double|triple|a quarter|(?:\d{1,3})%)"
_PACE = re.compile(
    rf"(?:at |to )?{_FACTOR} (?:of )?(?:(?:my|the|our|that|its) )?"
    r"(?:(?:normal|usual|current|original|daily|walking) )?(?:rate|pace|speed|distance|mileage)"
    r"|(?:halve|halved|double|doubled|triple|tripled) (?:the |my )?(?:pace|rate|speed|daily distance)"
    r"|(half|twice) as (?:fast|(?:much|far|many pages) (?:each|per|a) day)")
_DURATION = re.compile(
    rf"(?:for )?{_FACTOR} (?:as many |(?:of )?(?:the |my )?(?:number of )?)"
    r"(days?|weeks?|hours?|minutes?|time|duration)|"
    r"(?:halve|halved|double|doubled|triple|tripled) (?:the )?(?:number of )?"
    r"(days?|weeks?|hours?|minutes?|time|duration)")
_FACTORS = {"half": Fraction(1, 2), "a quarter": Fraction(1, 4), "twice": 2,
            "double": 2, "triple": 3, "halve": Fraction(1, 2)}
_RECALL = {"what's the plan", "what is the plan", "what's the total now",
           "how much would that be", "what was the estimate", "what's the total"}


def _interval(word):
    if word is None:
        return 1
    if word in _NUMBERS and _NUMBERS[word] > 0:
        return _NUMBERS[word]
    if word in _ORDINALS:
        return _ORDINALS[word]
    match = re.fullmatch(r"([1-9]\d{0,5})(st|nd|rd|th)?", word)
    if match:
        n = int(match[1])
        suffix = "th" if 11 <= n % 100 <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
        if match[2] in {None, suffix}:
            return n
    raise ValueError("How often should a whole day be off? For example, every third day.")


def _factor(match):
    word = match[1] or match[0].split()[0].removesuffix("d")
    if word.endswith("%"):
        return Fraction(int(word[:-1]), 100)
    return _FACTORS[word]


@dataclass(frozen=True)
class Schedule:
    rate: Rate
    span: Span
    rest_every: int = 0

    def days_off(self):
        if not self.rest_every:
            return 0
        if self.rate.per != "day" or self.span.unit not in {"week", "day"}:
            raise ValueError("I need a daily rate and a number of calendar days to count days off.")
        days = self.span.value * (7 if self.span.unit == "week" else 1)
        if days.denominator != 1:
            raise ValueError("How many whole calendar days should I count for the rest schedule?")
        return days // self.rest_every

    def amount(self):
        gross = total(self.rate, self.span)
        if gross is None:
            raise ValueError(f"How many {self.rate.per}s should I count at that rate?")
        return gross - self.days_off() * self.rate.value

    def describe(self):
        value = _value(self.amount(), self.rate.unit)
        if not self.rest_every:
            return f"At {self.rate} for {self.span}, that would be {value}."
        days = self.span.value * (7 if self.span.unit == "week" else 1)
        off = self.days_off()
        return (f"Taking a full day off every {_value(self.rest_every, 'day')} starting on day {self.rest_every} "
                f"leaves {_value(days - off, 'active day')} out of {days} ({_value(off, 'day')} off). "
                f"At {self.rate}, that would be {value}.")

    def explain(self):
        if not self.rest_every:
            return f"I used {self.rate} for {self.span} to get {_value(self.amount(), self.rate.unit)}."
        days = self.span.value * (7 if self.span.unit == "week" else 1)
        off = self.days_off()
        return (f"There are {off} complete groups of {self.rest_every} in {days} days. "
                f"{days} − {off} = {days-off} active days. "
                f"{days-off} × {self.rate.value} = {_value(self.amount(), self.rate.unit)}.")


class Scenario:
    """One hypothetical activity. Each accepted turn is an immutable snapshot."""

    def __init__(self, topic, rate, span):
        self.topic = topic
        self.history = [Schedule(rate, span)]
        self.basis = ""

    @property
    def current(self):
        return self.history[-1]

    def _changed(self, old, text, conditional, edited):
        action = _ACTION.match(text)
        body = text[action.end():].removesuffix(" instead").removesuffix(" as before")
        topic = _VERBS.get(action["verb"])
        hint = ""
        if body == "every other day" and action["verb"]:
            new = replace(old, rest_every=2)
        elif match := _EVERY.fullmatch(body):
            new = replace(old, rest_every=_interval(match[1] or match[2]))
        elif body in {"no breaks", "no days off", "no rest days", "every day", "without breaks",
                      "skip the breaks", "scratch the breaks", "drop the rest days"}:
            new = replace(old, rest_every=0)
        elif re.fullmatch(r"(?:(?:back to|at|use) )?(?:the |my )?(?:original|full|normal) (?:pace|rate|speed)", body):
            new = replace(old, rate=self.history[0].rate)
        elif match := _PACE.fullmatch(body):
            source = self.history[0] if re.search(r"\b(original|normal|usual)\b", body) else old
            new = replace(old, rate=replace(source.rate, value=source.rate.value * _factor(match)))
            if old.rate.per == "day" and re.search(r"\b(pace|speed|fast)\b", body):
                hint = "I'm assuming the same amount of time each active day. "
        elif match := _DURATION.fullmatch(body):
            unit = match[2] or match[3]
            if unit not in {"time", "duration"} and _time(unit) != old.span.unit:
                raise ValueError(f"Our example covers {old.span}. How long should the new one be?")
            new = replace(old, span=replace(old.span, value=old.span.value * _factor(match)))
            if old.rest_every:
                hint = "I'm changing the calendar duration and keeping the rest schedule. "
        else:
            # A bare report still belongs to the activity log. Only use
            # numeric replacements when the speaker marks a what-if or edit.
            if not conditional:
                return None
            try:
                rate, span = _amounts(body.removeprefix("at ").removeprefix("only "), "estimate")
            except (ZeroDivisionError, ValueError):
                if re.search(r"\b(?:rest|breaks?|off|pace|every|as many days)\b", body):
                    raise ValueError("What daily rate, duration or pattern of whole days off should I use?")
                if re.search(r"\b(?:days?|weeks?|hours?|minutes?)\b", body):
                    raise ValueError("Please give one positive rate or duration. I've kept the current plan.")
                return None
            if not (rate or span) or (rate and span and not edited):
                return None
            if rate and rate.unit != old.rate.unit:
                raise ValueError(f"Our rate is {old.rate}. Please use the same units or start a new example.")
            new = replace(old, rate=rate or old.rate, span=span or old.span)

        if ((old.rate.unit == "page" and re.search(r"\b(?:travel\w*|distance|mileage|far)\b", text))
                or (old.rate.unit != "page" and "pages" in body)):
            raise ValueError(f"Our example is for {self.topic}. Which activity did you mean?")
        if topic and topic != self.topic:
            raise ValueError(f"Our example is for {self.topic}. What rate and duration should I use for {topic}?")
        if new.span.value <= 0 or new.rate.value <= 0:
            raise ValueError("What positive rate and duration should I use?")
        return new, hint

    def reply(self, text):
        """Parse the entire edit before committing any part, including undo."""
        self.basis = ""
        text = re.sub(r"^ok(?:ay)?[.,!;: ]+", "", text)
        edited = bool(_EDIT.match(text)) and text not in {"no breaks", "no days off", "no rest days"}
        text = _LEAD.sub("", _EDIT.sub("", text) if edited else text)
        distance = self.current.rate.unit != "page"
        question = terms._QUESTION.match(text)
        if question and re.search(r"\b(?:would|could|can|will) i\b", question[0]):
            if not terms._compatible(self.topic, question[0]):
                return None
            tail = text[question.end():].strip(" ,")
            if not tail:
                text = "what's the plan"
            elif terms._SPAN.fullmatch(tail):
                text = "what if " + tail
        if text in _RECALL or (distance and text in {"how far would that be", "how far is that"}):
            self.basis = self.current.explain()
            return self.current.describe()
        undo = _UNDO.match(text)
        if undo:
            text = _LEAD.sub("", text[undo.end():])
            if len(self.history) < 2:
                return "There are no edits to undo in this example. " + self.current.describe()
        base = self.history[-2] if undo else self.current
        conditional = edited or bool(_IF.match(text) or re.match(r"^(?:make (?:that|it)|change (?:it|that) to) ", text))
        text = re.sub(r"^(?:make (?:that|it)|change (?:it|that) to) ", "", _IF.sub("", text))
        tail = _TAIL.search(text)
        if tail and terms._QUESTION.match(tail[1]) and not terms._QUESTION.fullmatch(tail[1]):
            # A question can carry its own time window. Leave a fresh
            # rate-plus-question pair to the full observation reader.
            if terms._RATE.search(text[:tail.start()]):
                return None
        if tail and (terms._QUESTION.fullmatch(tail[1]) or tail[1] in {
                "how far would that be", "how much would that be", "what would that be",
                "what would my total be"}):
            if not terms._compatible(self.topic, tail[1]):
                return None
            text = text[:tail.start()]
        prefix = ""
        if undo:
            prefix = ("Removing the rest days. " if self.current.rest_every and not base.rest_every
                      else "I've undone the last change. ")
        try:
            if not text and undo:
                new, hint = base, ""
            else:
                changed = self._changed(base, text, conditional or bool(undo), edited or bool(undo))
                if not changed:
                    if undo:
                        return "I couldn't read the replacement, so I left the example unchanged."
                    return None
                new, hint = changed
            answer = new.describe()
        except ValueError as error:
            return str(error)

        if undo:
            self.history.pop()
        if new != base:
            self.history.append(new)
        self.basis = new.explain()
        original = self.history[0]
        if (new.span != base.span and new.rate.value != original.rate.value
                and new.rate == base.rate and new.rate.per == original.rate.per):
            alternative = replace(new, rate=original.rate)
            answer += (f" At the original {original.rate}, the same {new.span} would give "
                       f"{_value(alternative.amount(), original.rate.unit)}.")
        return prefix + hint + answer
