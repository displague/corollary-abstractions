"""Independent symbolic comparator for one turn correcting a downstairs shutoff.

Predictions before testing: explicit exceptions and negated shutoffs should
identify one room. Naming the two lights to switch off should give the same
answer by complement. Alternatives and contradictions should yield None.
Expect misses when the exception is implicit or depends on pronoun resolution.
No estimated accuracy on unseen wording.
"""

import re


_ROOMS = {"hall", "den", "kitchen"}
_ROOM = re.compile(r"\b(?:hall|den|kitchen)\b")
_SWITCH = r"(?:turn|switch|shut|power)"
_OFF = rf"{_SWITCH} (?:off X|X off)|X (?:should |must |can |will )?(?:go |be |stay )?off"
_KEEP = (
    r"(?:except(?: for)?|other than|apart from|not|skip|omit|exclude|spare|save|"
    r"leave out|without|avoid|make an exception for) X|"
    r"(?:leave|keep) (?:on X|X (?:alone|untouched|out|as is|on|lit|running|be))|"
    r"X (?:should |must |can |will |needs to )?(?:stays? |remains? |be |is )"
    r"(?:on|lit|untouched|excluded|exempt|left on|exception)|"
    r"X (?:should|must|will) not (?:go|be turned|be switched) off|"
    rf"(?:do not|never|not to) (?:touch X|{_SWITCH} (?:off X|X off))"
)


def _role(phrase: str) -> str | None:
    # Consume negated commands before looking for positive shutoff commands.
    marked = _ROOM.sub("X", phrase)
    rest, kept = re.subn(rf"\b(?:{_KEEP})\b", " ", marked)
    off = re.search(rf"\b(?:{_OFF})\b", rest)
    if bool(kept) == bool(off):
        return None
    return "keep" if kept else "off"


def exclude(text: str) -> str | None:
    """Return the single exempt room, or abstain when the correction is unclear."""
    text = text.lower().replace("’", "'").replace("don't", "do not")
    text = re.sub(r"\bhallway\b", "hall", text)
    if re.search(r"\bnot only\b|\b(?:do not|never)\b.*\bexcept\b", text):
        return None
    text = re.sub(r"\b(?:lights?|lamps?)(?: in)?\b|\b(?:the|please|only)\b", " ", text)
    text = re.sub(r"\s+", " ", text.strip())
    if re.search(r"\b(?:or|either|maybe|perhaps|unless|if|not sure|never mind|"
                 r"not (?:leave|keep|exclude|skip|spare|except))\b", text):
        return None
    text = re.sub(r"\b(?:everything|all|anything) but\b", "except", text)
    names = set(_ROOM.findall(text))
    if not names:
        return None
    if len(names) == 1:
        return next(iter(names)) if _role(text) == "keep" else None

    # A coordinated pair can share a single shutoff verb.
    pair = re.sub(rf"{_ROOM.pattern} *(?:and|&|,) *{_ROOM.pattern}", "hall", text)
    if len(names) == 2 and len(_ROOM.findall(pair)) == 1 and _role(pair) == "off":
        return (_ROOMS - names).pop()

    kept, off = set(), set()
    for clause in re.split(r"\b(?:and|but|while)\b|[,.;!—]", text):
        mentioned = set(_ROOM.findall(clause))
        if not mentioned:
            continue
        role = _role(clause)
        if len(mentioned) != 1 or role is None:
            return None
        (kept if role == "keep" else off).update(mentioned)
    if kept & off:
        return None
    candidates = kept or _ROOMS - off
    return next(iter(candidates)) if len(candidates) == 1 else None
