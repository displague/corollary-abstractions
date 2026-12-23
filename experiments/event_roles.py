"""Position, identity and action controls from EVENT-ROLES.md. No fitting or keys."""
from dataclasses import dataclass
import re


TOKEN = re.compile(r"[A-Za-z]+|[0-9]+|[^ \t\n\r]")


def tokens(raw):
    if not raw.isascii() or len(raw) > 600:
        return ()
    words = tuple(TOKEN.findall(raw))
    return words if len(words) < 96 else ()


@dataclass(frozen=True)
class Frame:
    person: int | None = None
    verb: int | None = None
    ambiguous: bool = False


class Position:
    def __init__(self, last=False):
        self.last = last

    def __call__(self, words, query):
        names = [i for i, w in enumerate(words) if i and w.istitle()]
        if query:
            return Frame(names[0]) if len(names) == 1 else Frame(ambiguous=len(names) > 1)
        if not names and words and words[0].istitle():
            names.append(0)
        return Frame(names[-1 if self.last else 0]) if names else Frame()


def form(words, i):
    return words[i].lower() if i is not None else None


def assess(source, question, first, second, lemmas, *, identity=True, action=True):
    """Inspect proposed roles. A missing action link cannot establish a match."""
    if first.ambiguous or second.ambiguous:
        return "ambiguous"
    actor, asked = form(source, first.person), form(question, second.person)
    if identity and asked is not None:
        if actor is None:
            return "unresolved"
        if actor != asked:
            return "other person"
    event, request = form(source, first.verb), form(question, second.verb)
    if action and event and request:
        if event == request:
            return "literal"
        if lemmas.get(event, frozenset()) & lemmas.get(request, frozenset()):
            return "lemma"
        return "other action"
    return "unchecked"


ACCEPT = ("literal", "lemma", "regular", "unchecked")


def quantity_sentence(words):
    """Locate a single sentence owning all explicit digits. Keep full input otherwise."""
    digits = [i for i, word in enumerate(words) if word.isdigit()]
    if len(digits) < 2:
        return 0, len(words)
    end = [i+1 for i, w in enumerate(words) if w in (".", "!", "?")]
    if any(digits[0] < i <= digits[-1] for i in end):
        return 0, len(words)
    return (max((i for i in end if i <= digits[0]), default=0),
            min((i for i in end if i > digits[-1]), default=len(words)))


def restore(frame, offset):
    def shift(value):
        return value+offset if value is not None else None
    return Frame(shift(frame.person), shift(frame.verb), frame.ambiguous)
