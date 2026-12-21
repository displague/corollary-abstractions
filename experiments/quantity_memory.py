"""Conversation-local rates and durations. No training, clock or location access.

Predictions before running the controls:
* A context-free multiplier reader cannot use yesterday's stated rate after a
  topic switch. Echoing the last number will also miss each nontrivial product.
* A rate learned as an ability or a target warrants a conditional total.
  A yes to the specific question may ground that interval, never a later one.
* The same multiplication should work for pages and miles. A time conversion
  within a clock or calendar should be exact. Daily mileage alone cannot say
  how far someone ran in a particular hour.
* A comparison, another person or a rejected plan must never silently change
  a rate. A hypothetical result may answer a question without rewriting it.
"""

from dataclasses import dataclass
from fractions import Fraction
import re


_DISTANCE = {"mile": "mile", "mi": "mile", "kilometer": "km", "kilometre": "km",
             "km": "km", "meter": "m", "metre": "m"}
_UNITS = {**_DISTANCE, "page": "page"}
_ACTIVITY = {
    "running": "run ran running jog jogged jogging",
    "walking": "walk walked walking hike hiked hiking",
    "cycling": "ride rode ridden riding bike biked biking cycle cycled cycling",
    "driving": "drive drove driven driving",
    "reading": "read reading",
}
_VERBS = {v: a for a, verbs in _ACTIVITY.items() for v in verbs.split()}
_NUMBERS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve "
                    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),
                    range(21)))
_NUMBERS.update({"a": 1, "an": 1, "half an": Fraction(1, 2), "half a": Fraction(1, 2)})
_NUM = r"(?:\d{1,9}(?:\.\d{1,6}|/\d{1,6})?|\.\d{1,6}|" + "|".join(_NUMBERS) + ")"
_TIME = r"(?:minutes?|mins?|hours?|hrs?|days?|weeks?)"
_RATE = re.compile(
    rf"(?P<n>{_NUM})\s*(?:(?P<short>mph|kph)|"
    rf"(?P<unit>{'|'.join(_UNITS)})s?\s*(?:(?:a |an |each |every |per |/ ?)"
    rf"(?P<time>{_TIME})|(?P<freq>daily|weekly|hourly)|/(?P<symbol>h)))")
_SPAN = re.compile(rf"(?:for |over |in |after )?(?:the )?(?:last |past )?"
                   rf"(?P<n>{_NUM})\s*(?P<time>{_TIME})(?: now| straight| so far)?")
_SPEAKER = re.compile(
    r"^(?:i(?:'m| am) (?:a )?(?:distance |long[ -]distance )?"
    r"(?:runner|walker|cyclist|reader|driver) (?:that |who |and i )?|"
    r"(?:i |i've |i'm |i am |i have )(?:(?:have |'ve )?been )?)"
    r"(?P<mode>can |could |usually |typically |normally |actually |only |"
    r"want to |aim to |plan to |hope to |(?:am )?going to |will |did )?"
    rf"(?P<verb>{'|'.join(_VERBS)})\b(?: at(?: a (?:rate|pace) of)?)? ?")
_QUESTION = re.compile(
    r"(?:how far|how many (?:miles|kilometres|kilometers|pages)|"
    r"what(?:'s| is| was| about) (?:my |the )?(?:total )?(?:distance|mileage|total|page count))"
    r"(?: (?:have|did|do|can|could|would|will) i (?:have )?(?:travelled|traveled|travel|"
    rf"covered|cover|gone|go|get|{'|'.join(_VERBS)}))?"
    r"(?: in total| altogether| total| so far| then| now)?")
_EDIT = re.compile(r"^(?:actually|sorry|correction|i meant|make that|no)[ ,:]+(?:it was |i meant |make that )?")
_IF = re.compile(r"^(?:what if |if |suppose |say |what about |how about )")
# Do not translate days into hours of activity.
_SCALE = {"minute": 1, "hour": 60, "day": 1, "week": 7}


def _number(text):
    n = _NUMBERS[text] if text in _NUMBERS else Fraction(text)
    if n <= 0:
        raise ValueError
    return Fraction(n)


def _time(text):
    key = text.rstrip("s")
    return {"min": "minute", "hr": "hour", "h": "hour"}.get(key, key)


def _value(n, unit):
    plural = "" if n == 1 or unit in {"km", "m"} else "s"
    return f"{n} {unit}{plural}"


@dataclass(frozen=True)
class Rate:
    value: Fraction
    unit: str
    per: str
    kind: str

    def __str__(self):
        return f"{_value(self.value, self.unit)} per {self.per}"


@dataclass(frozen=True)
class Span:
    value: Fraction
    unit: str

    def __str__(self):
        return _value(self.value, self.unit)


def total(rate, span):
    if (rate.per in {"day", "week"}) != (span.unit in {"day", "week"}):
        return None
    return rate.value * span.value * _SCALE[span.unit] / _SCALE[rate.per]


def _kind(head):
    if not head:
        return "estimate"
    mode = (head["mode"] or "").strip()
    if mode in {"can", "could"}:
        return "ability"
    if mode.endswith("to") or mode == "will":
        return "goal"
    if mode in {"usually", "typically", "normally"}:
        return "usual"
    if mode in {"actually", "did"} or head["verb"] in {
        "ran", "walked", "hiked", "jogged", "rode", "ridden", "drove", "driven", "cycled", "biked",
    }:
        return "reported"
    return "usual"


@dataclass(frozen=True)
class Record:
    rate: Rate | None = None
    span: Span | None = None
    confirmed: bool = False
    disputed: bool = False


def _amounts(body, kind):
    """Consume the complete quantity phrase. Reject extra unassigned claims."""
    rate = span = None
    match = _RATE.match(body)
    if match:
        unit = "mile" if match["short"] == "mph" else "km" if match["short"] else _UNITS[match["unit"]]
        per = (_time(match["time"]) if match["time"] else
               {"daily": "day", "weekly": "week"}.get(match["freq"], "hour"))
        rate = Rate(_number(match["n"]), unit, per, kind)
        body = body[match.end():].strip(" ,")
    if body:
        match = _SPAN.fullmatch(body)
        if not match:
            raise ValueError
        span = Span(_number(match["n"]), _time(match["time"]))
    return rate, span


def _activity(words):
    names = {_VERBS[w] for w in words.split() if w in _VERBS}
    if len(names) == 1:
        return names.pop()
    return None


def _compatible(topic, question):
    """A named activity and a named unit, when present, must both fit."""
    if _activity(question) not in {None, topic}:
        return False
    if "page" in question:
        return topic == "reading"
    if re.search(r"\b(?:distance|mileage|far|miles|travel\w*|kilomet\w+)\b", question):
        return topic != "reading"
    return True


class QuantityMemory:
    """A separate active record per activity. Everything lives in this session."""

    def __init__(self):
        self._records = {}
        self._last = None
        self._explanation = ""
        self.interrupt()

    def interrupt(self):
        self.pending = False
        self._waiting = None

    def why(self):
        return self._explanation

    def scaled(self, factor: Fraction, *, distance_only=False):
        """Project a total in its own units. This never changes a personal fact."""
        topic = self._topic("distance") if distance_only else self._last
        record = self._records.get(topic)
        if not record or record.disputed or not record.rate or not record.span or factor <= 0:
            return None
        n = total(record.rate, record.span)
        if n is None:
            return None
        before = _value(n, record.rate.unit)
        after = _value(n * factor, record.rate.unit)
        assumed = "" if record.confirmed else f" Assuming {record.rate} for {record.span},"
        if assumed:
            return f"{assumed.strip()} {before} × {factor} would be {after}."
        return f"Your {topic} total was {before}. At {factor} times that, it would be {after}."

    def summary(self):
        lines = []
        for topic, record in self._records.items():
            facts = []
            if record.rate:
                facts.append(f"{record.rate} ({record.rate.kind})")
            if record.span:
                facts.append(str(record.span))
            if record.confirmed:
                facts.append("you reported that average for this period")
            elif record.disputed:
                facts.append("that wasn't your average for this period")
            lines.append(f"{topic.capitalize()} — {', '.join(facts)}.")
        return " ".join(lines)

    def _topic(self, phrase):
        explicit = _activity(phrase)
        if explicit:
            return explicit
        if "page" in phrase:
            return "reading"
        if re.search(r"\b(?:distance|mileage|far|mile|miles|travel\w*|kilomet\w+)\b", phrase):
            found = [k for k in self._records if k != "reading"]
            return found[0] if len(found) == 1 else None
        return self._last

    def _answer(self, topic, record, *, hypothetical=False, question=False):
        rate, span = record.rate, record.span
        self._explanation = ""
        # A clarification can concern an uncommitted rate on another topic.
        self._waiting = None if hypothetical else (topic, record)
        if not rate:
            return f"What was your average per {span.unit} over that period of {topic}?"
        if not span:
            if hypothetical or question:
                return f"How long should I use {rate} for?"
            if rate.kind == "ability":
                verb = "read" if rate.unit == "page" else "cover"
                return f"You can {verb} {rate}. I'll remember that for this chat."
            if rate.kind == "goal":
                return f"I'll remember your {topic} goal of {rate}."
            return f"Got it. I'll remember {rate} for {topic}."
        n = total(rate, span)
        if n is None:
            return f"I have {rate}. How many {rate.per}s should I count?"
        if record.disputed:
            return f"How much did you actually average per {rate.per}?"
        units = _value(n, rate.unit)
        self._explanation = f"I multiplied {rate} by {span} to get {units}."
        if hypothetical:
            return f"At {rate} for {span}, that would be {units}."
        if record.confirmed:
            return f"That's {units} in {span} at {rate}."
        if rate.kind == "ability":
            self._explanation += " You told me what you can do. I don't know if you did it."
        elif rate.kind == "goal":
            self._explanation += " You described a goal. I don't know if you reached it."
        else:
            self._explanation += " I'm assuming that rate applied over the whole period."
        self.pending = True
        verb = "read" if rate.unit == "page" else "covered"
        return f"If you averaged {rate}, you'd have {verb} {units} in {span}. Was that your actual average?"

    def reply(self, text):
        text = " ".join(text.casefold().replace("’", "'").split())
        asks = text.endswith("?")
        text = text.replace("i'll ", "i will ").rstrip(" .?!")
        if not text or len(text) > 500:
            return None
        pending, waiting = self.pending, self._waiting
        self.interrupt()
        if pending and not asks and text in {
            "yes", "yeah", "y", "that's right", "correct", "i did", "no", "n", "nope",
        }:
            topic = self._last
            record = self._records[topic]
            if text in {"no", "n", "nope"}:
                self._records[topic] = Record(record.rate, record.span, disputed=True)
            else:
                self._records[topic] = Record(record.rate, record.span, True)
            return self._answer(topic, self._records[topic])

        phrase = text
        question = None
        # A suffix question and a single statement form one observation.
        parts = re.split(r"(?:[,;.] +| +)(?:so |and )?(?=how (?:far|many) |what(?:'s| is| was) )", text)
        if len(parts) <= 2 and (match := _QUESTION.match(parts[-1])):
            rest = parts[-1][match.end():].strip(" ,")
            if rest and not _SPAN.fullmatch(rest):
                return None
            phrase = " ".join([*parts[:-1], rest]).strip()
            question = match[0]
        if question and not phrase:
            topic = self._topic(question)
            if topic and not _compatible(topic, question):
                return "Which activity should I use?"
            if topic is None and self._records:
                return "Which activity do you mean?"
            if topic not in self._records:
                return None
            self._last = topic
            return self._answer(topic, self._records[topic], question=True)

        edited = bool(_EDIT.match(phrase))
        phrase = _EDIT.sub("", phrase)
        hypothetical = bool(_IF.match(phrase)) or bool(
            question and re.search(r"\b(?:would|could|can|will)\b", question))
        phrase = _IF.sub("", phrase)
        head = _SPEAKER.match(phrase)
        body = phrase[head.end():] if head else phrase
        if not (_RATE.match(body) or _SPAN.fullmatch(body)):
            return None
        if not (head or waiting or (self._records and (edited or hypothetical or question))):
            return None
        try:
            rate, span = _amounts(body, _kind(head))
        except (ValueError, ZeroDivisionError):
            return "Could you give me one positive rate and one time period?"
        continued = waiting and not head and not question
        if continued:
            topic, old = waiting
        else:
            topic = _VERBS[head["verb"]] if head else self._topic(question or "")
            old = self._records.get(topic, Record())
        if not topic:
            return "Which activity is this for?"
        if question and not _compatible(topic, question):
            return "Which activity should I use?"
        if rate and (rate.unit == "page") != (topic == "reading"):
            return "Which activity is this rate for?"
        pending = pending and topic == self._last
        # A planned interval cannot replace a trip the user already described.
        if _kind(head) in {"ability", "goal"} and (span or old.span):
            hypothetical = True
        if asks and not question:
            hypothetical = True
        if rate and not head and (pending or old.disputed):
            rate = Rate(rate.value, rate.unit, rate.per, "reported")
        reported = (rate and rate.kind == "reported" and (span or old.span)
                    and (span or edited or pending or old.disputed))
        current = Record(rate or old.rate, span or old.span, bool(reported))
        if old.disputed and not rate and not hypothetical:
            current = Record(old.rate, span or old.span, disputed=True)
        if current.rate and current.span and total(current.rate, current.span) is None:
            return self._answer(topic, current, hypothetical=hypothetical)
        if not hypothetical:
            self._records[topic] = current
            self._last = topic
        return self._answer(topic, current, hypothetical=hypothetical, question=bool(question))
