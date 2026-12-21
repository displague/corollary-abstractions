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
_UNDO = re.compile(r"^(?:scratch that|forget that|undo(?: (?:that|the) last change| that)?|"
                   r"cancel that|never mind)(?:$|[.,!;: ]+)")
_LEAD = re.compile(r"^(?:(?:ok(?:ay)?|on second thought|and|then|actually|sorry|instead|now|but|so)[.,!;: ]+)+")
_IF = re.compile(r"^(?:what happens if|how (?:about|far|many|much)(?: would i get)? if) ")
_TAIL = re.compile(r"[, .]+((?:how|what(?:'s)?|where) .+)$")
_ASK_TOTAL = re.compile(r"(?:how (?:far|much) would that be(?: altogether)?|what would (?:that|my total) be|"
                        r"what(?:'s| is) (?:the|my) total(?: then| now)?|where does that put me|"
                        r"how many pages would i finish)")
_KEEP = re.compile(r"^(?:i )?(?:keep (?:that|this) (?:pace|rate|up) for|"
                   r"stretch (?:the|my) (?:trip|plan) to|make (?:that|it)|change (?:it|that) to) ")
_START = re.compile(r",? (?:starting|beginning) (?:on|with) day (\d{1,6})$")
_FIELD = re.compile(r"^undo (?:the |that )?change to (?:the |my )?"
                    r"(pace|rate|daily distance|daily page count|duration|trip length|number of days)"
                    r"(?:,? but keep (?:the|my) (longer|shorter) (?:plan|trip|duration))?$")
_ACTION = re.compile(
    rf"^(?:(?:i|we) )?(?:also |only |just )?(?:(?P<verb>{'|'.join(_VERBS)}|travel|travelled|"
    r"traveled|go|went) )?(?:also |only |just )?")
_FACTOR = r"(half|twice|double|triple|a quarter|(?:\d{1,3})%)"
_PACE = re.compile(
    rf"(?:at |to )?{_FACTOR} (?:of )?(?:(?:my|the|our|that|its) )?"
    r"(?:(?:normal|usual|current|original|daily|walking) )?(?:rate|pace|speed|distance|mileage)"
    r"|(?:halve|halved|double|doubled|triple|tripled) (?:the |my )?(?:pace|rate|speed|daily distance|daily page count)"
    r"|(half|twice) as (?:fast|(?:much|far|many pages) (?:(?:on )?(?:each|per|a) (?:(?P<day>\w+) )?day|"
    r"on the days i (?:do )?\w+))")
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
    raise ValueError("How often should a whole day be off? Try 'What if I rest every third day?'")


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
    rest_start_day: int = 0

    def days_off(self):
        if not self.rest_every:
            return 0
        if self.rate.per != "day" or self.span.unit not in {"week", "day"}:
            raise ValueError("I need a daily rate and a number of calendar days to count days off.")
        days = self.span.value * (7 if self.span.unit == "week" else 1)
        if days.denominator != 1:
            raise ValueError("How many whole calendar days should I count for the rest schedule?")
        first = self.rest_start_day or self.rest_every
        return max(0, 1 + (days - first) // self.rest_every)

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
        return (f"Taking a full day off every {_value(self.rest_every, 'day')} starting on day {self.rest_start_day or self.rest_every} "
                f"leaves {_value(days - off, 'active day')} out of {days} ({_value(off, 'day')} off). "
                f"At {self.rate}, that would be {value}.")

    def explain(self):
        if not self.rest_every:
            return f"I used {self.rate} for {self.span} to get {_value(self.amount(), self.rate.unit)}."
        days = self.span.value * (7 if self.span.unit == "week" else 1)
        off = self.days_off()
        return (f"I counted every {self.rest_every} days from day {self.rest_start_day or self.rest_every}. "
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
        body = text[action.end():].removesuffix(" instead").removesuffix(" as before").removesuffix(" in all")
        topic = _VERBS.get(action["verb"])
        hint = ""
        start = _START.search(body)
        if start and _EVERY.fullmatch(body[:start.start()]):
            if int(start[1]) < 1:
                raise ValueError("Which day, starting at day 1, is the first day off?")
            body = body[:start.start()]
        # Validate a replacement's stated old value against the actual
        # schedule before dropping the contrast from the sentence.
        if " instead of " in body:
            new_text, previous = body.split(" instead of ", 1)
            if _EVERY.fullmatch(new_text) and previous.startswith("every "):
                if _interval(previous[6:].removesuffix(" day")) != old.rest_every:
                    raise ValueError("Which rest schedule should I replace?")
                body = new_text
            elif terms._RATE.fullmatch(new_text) and re.fullmatch(terms._NUM, previous):
                try:
                    replacement, _ = _amounts(new_text, "estimate")
                    matches = (replacement.unit == old.rate.unit and replacement.per == old.rate.per
                               and terms._number(previous) == old.rate.value)
                except (ZeroDivisionError, ValueError):
                    matches = False
                if not matches:
                    raise ValueError(f"The current rate is {old.rate}. Which rate should I use? "
                                     "Start the new rate with 'What if'.")
                body = new_text
        if body == "every other day" and action["verb"]:
            updates = {"rest_every": 2, "rest_start_day": 0}
        elif match := _EVERY.fullmatch(body):
            updates = {"rest_every": _interval(match[1] or match[2]), "rest_start_day": int(start[1]) if start else 0}
        elif body in {"no breaks", "no days off", "no rest days", "every day", "without breaks",
                      "skip the breaks", "scratch the breaks", "drop the rest days"}:
            updates = {"rest_every": 0, "rest_start_day": 0}
        elif (pace := _PACE.fullmatch(body)) or re.fullmatch(
                r"(?:(?:back to|at|use) )?(?:the |my )?(?:original|full|normal) (?:pace|rate|speed|daily distance)", body):
            source = self.history[0] if not pace or re.search(r"\b(original|normal|usual)\b", body) else old
            if re.search(r"\b(?:daily|days?)\b", body) and (old.rate.per != "day" or source.rate.per != "day"):
                raise ValueError("I need a daily rate for that change. Which rate should I use?")
            if "walking" in body.split() and self.topic != "walking":
                raise ValueError(f"Our example is for {self.topic}. Which activity did you mean?")
            if pace and pace["day"] not in {None, "active"} and _VERBS.get(pace["day"]) != self.topic:
                raise ValueError(f"Our plan only counts days spent {self.topic}. Which rate should I use?")
            if "on the days" in body and _VERBS.get(body.split()[-1]) != self.topic:
                raise ValueError(f"Which rate should I use for {self.topic}?")
            updates = {"rate": replace(source.rate, value=source.rate.value * _factor(pace)) if pace else source.rate}
            if pace and old.rate.per == "day" and re.search(r"\b(pace|speed|fast)\b", body):
                hint = "I'm assuming the same amount of time each active day. "
        elif match := _DURATION.fullmatch(body):
            unit = match[2] or match[3]
            if unit not in {"time", "duration"} and _time(unit) != old.span.unit:
                raise ValueError(f"Our example covers {old.span}. How long should the new one be?")
            updates = {"span": replace(old.span, value=old.span.value * _factor(match))}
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
                if re.search(r"\b(?:a bit|a little|somewhat|slightly)\b", body):
                    raise ValueError(f"The current rate is {old.rate}. What should I use instead?")
                if re.search(r"\b(?:rest|breaks?|off|pace|every|as many days)\b", body):
                    raise ValueError("What daily rate, duration or pattern of whole days off should I use?")
                if re.search(r"\b(?:days?|weeks?|hours?|minutes?)\b", body):
                    raise ValueError("Please give one positive rate or duration. I've kept the current plan.")
                return None
            if not (rate or span) or (rate and span and not edited):
                return None
            if rate and rate.unit != old.rate.unit:
                raise ValueError(f"Our rate is {old.rate}. Please use the same units or start a new example.")
            updates = {}
            if rate:
                updates["rate"] = rate
            if span:
                updates["span"] = span

        if ((old.rate.unit == "page" and re.search(r"\b(?:travel\w*|distance|mileage|far)\b", text))
                or (old.rate.unit != "page" and "page" in body)):
            raise ValueError(f"Our example is for {self.topic}. Which activity did you mean?")
        if topic and topic != self.topic:
            raise ValueError(f"Our example is for {self.topic}. What rate and duration should I use for {topic}?")
        new = replace(old, **updates)
        if new.span.value <= 0 or new.rate.value <= 0:
            raise ValueError("What positive rate and duration should I use?")
        return new, hint, updates.keys()

    def _undo_field(self, request):
        """Restore the last different value of one field, keeping the rest."""
        field = "span" if request[1] in {"duration", "trip length", "number of days"} else "rate"
        if ("page" in request[1] and self.topic != "reading"
                or "distance" in request[1] and self.topic == "reading"):
            raise ValueError(f"Our example is for {self.topic}. Which change do you mean?")
        if request[2]:
            start, end = self.history[0].span, self.current.span
            if (field != "rate" or start.unit != end.unit or start.value == end.value
                    or (request[2] == "longer") != (end.value > start.value)):
                raise ValueError("Which duration do you want to keep?")
        for previous in reversed(self.history[:-1]):
            value = getattr(previous, field)
            if value != getattr(self.current, field):
                if request[1] == "number of days" and (self.current.span.unit != "day" or previous.span.unit != "day"):
                    raise ValueError(f"The duration changed from {previous.span} to {self.current.span}. "
                                     "Which duration should I use?")
                if request[1].startswith("daily ") and (self.current.rate.per != "day" or previous.rate.per != "day"):
                    raise ValueError(f"The rate changed from {previous.rate} to {self.current.rate}. "
                                     "Which rate should I use?")
                return replace(self.current, **{field: value})
        raise ValueError(f"I haven't changed the {'duration' if field == 'span' else 'rate'} in this plan.")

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
        asks_actual = False
        tail = _TAIL.search(text)
        if tail:
            if terms._QUESTION.fullmatch(tail[1]) or _ASK_TOTAL.fullmatch(tail[1]):
                if not terms._compatible(self.topic, tail[1]):
                    if edited:
                        return f"Our plan is for {self.topic}. Which activity do you want to change?"
                    return None
                if edited and tail[1].startswith("how many "):
                    unit = terms._UNITS.get(tail[1].split()[2].removesuffix("s"))
                    if unit and unit != self.current.rate.unit:
                        return f"The plan uses {self.current.rate}. Which units should the new plan use?"
                asks_actual = bool(re.search(r"\b(?:(?:did|have) i|was|so far)\b", tail[1]))
                text = text[:tail.start()]
            elif edited and terms._QUESTION.match(tail[1]):
                return "Do you want to revise the plan or describe a separate activity?"
            elif terms._QUESTION.match(tail[1]) and terms._RATE.search(text[:tail.start()]):
                # A question can supply its own time window. Hand fresh
                # examples back to the reader that combines both clauses.
                return None
        field = _FIELD.fullmatch(text)
        undo = None if field else _UNDO.match(text)
        if undo:
            text = _LEAD.sub("", text[undo.end():])
            if len(self.history) < 2:
                return "There are no edits to undo in this example. " + self.current.describe()
        base = self.history[-2] if undo else self.current
        condition = _IF.match(text) or terms._IF.match(text)
        conditional = edited or bool(condition or _KEEP.match(text))
        text = _KEEP.sub("", text[condition.end():] if condition else text)
        prefix = ""
        if undo:
            prefix = ("Removing the rest days. " if self.current.rest_every and not base.rest_every
                      else "I've undone the last change. ")
        try:
            if field:
                new, hint = self._undo_field(field), ""
            elif not text and undo:
                new, hint = base, ""
            else:
                new, hint = base, ""
                # Count explicit assignments even if one repeats the current value.
                assigned = set()
                for clause in text.split(" but "):
                    changed = self._changed(new, clause, conditional or bool(undo), edited or bool(undo))
                    if not changed:
                        if undo or new is not base:
                            return "I couldn't read the whole change, so I left the example unchanged."
                        return None
                    new, note, fields = changed
                    if assigned.intersection(fields):
                        return "Which change should I use? I've kept the current plan."
                    assigned.update(fields)
                    hint += note
            # A fresh report with a question belongs to the log. Only
            # clarify the conflict once we know this turn edits the plan.
            if asks_actual:
                return "Do you want to change the plan or check what you actually did?"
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
