"""A tiny proposal model over an external lexicon. No equations or noun ids.

The recurrent encoder tags each mention and points from each change verb to
its argument (or to NONE for an explicitly rejected alternative). These are
hypotheses about intent. A successful calculation cannot verify the reading.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import re


# The four forms carry grammatical information, never the magnitude.
FORMS = ("do", "does", "done", "doing")
VERBS = {
    form: (tag, value)
    for words, value in [
        ("double doubles doubled doubling", Fraction(2)),
        ("triple triples tripled tripling", Fraction(3)),
        ("halve halves halved halving", Fraction(1, 2)),
        ("quadruple quadruples quadrupled quadrupling", Fraction(4)),
    ]
    for form, tag in zip(words.split(), FORMS)
}
# Only discourse and grammar features enter the model. Unknown vocabulary
# is a request for clarification, never silently dropped.
CUES = {
    "query": "what how which tell show find calculate determine predict",
    "effect": ("affect affects affected impact effect happen happens happened change changes changed "
               "become becomes result resulting alter alters influence influences scale scales vary "
               "varies respond responds be get expect follows"),
    "if": "if when suppose assuming assume say imagine given whenever after once with as",
    "but": "but except",
    "instead": "instead rather",
    "of": "of than",
    "not": "not never without",
    "keep": "hold holding keep keeping leave leaving stays stay remains remain held kept left",
    "fixed": "fixed constant unchanged steady same alone still",
    "and": "and while also simultaneously both then whilst",
    "is": "is are was were being gets",
    "aux": "will would should could can does do did have has",
    "pre": "to on for in about at by under from",
    "person": "i we you me us my our your",
    "skip": "the a an its it this that now please just only so here exactly much factor",
}
WORDS = {word: cue for cue, forms in CUES.items() for word in forms.split()}
VOCAB = ["pad", "q", *FORMS, *(key for key in CUES if key != "skip")]
IDS = {t: i for i, t in enumerate(VOCAB)}
Q = IDS["q"]
FACTORS = frozenset(IDS[t] for t in FORMS)
TARGET, BOUND, FIXED, OMIT = range(4)


class Clarify(ValueError):
    """No safe interpretation within the supported fragment."""


@dataclass(frozen=True)
class Turn:
    tokens: tuple[int, ...]
    names: dict[int, str]
    factors: dict[int, Fraction]


@dataclass(frozen=True)
class Reading:
    output: str | None
    changes: dict[str, Fraction]
    fixed: tuple[str, ...] = ()


def _coordination(items):
    """Expand a single explicit shared verb before assigning mention positions."""
    if not any(word == "both" for word, _ in items):
        return items
    if sum(word == "both" for word, _ in items) != 1:
        raise Clarify("Please use 'both' with just one pair of inputs.")
    # Only 'double both A and B', 'both A and B are doubled' and
    # 'A and B both double' (including optional auxiliaries).
    if sum(word in FORMS for word, _ in items) == 1:
        words = [word for word, _ in items]
        i = words.index("both")
        if i and words[i-1] in FORMS and words[i+1:i+4] == ["q", "and", "q"]:
            return items[:i] + items[i+1:i+3] + [items[i-1]] + items[i+3:]
        if words[i+1:i+4] == ["q", "and", "q"]:
            left, end = i + 1, i + 4
        elif i >= 3 and words[i-3:i] == ["q", "and", "q"]:
            left, end = i - 3, i + 1
        else:
            raise Clarify("Name both inputs and their common change.")
        j = end + int(words[end:end+1] in (["is"], ["aux"]))
        if j < len(items) and words[j] in FORMS:
            return (items[:min(left, i)] + [items[j], items[left], ("and", None),
                                          items[j], items[left+2]] + items[j+1:])
    raise Clarify("Please give one change per input.")


def tokenize(text: str, lexicon: dict[str, str], *, tentative=False) -> Turn:
    if len(text) > 500:
        raise Clarify("Please ask one short question at a time.")
    text = text.lower().replace("’", "'")
    if tentative:
        # Unknown words may carry assumptions. This path can only ASK.
        if re.search(r"\b(or|either|unknown|unspecified|unless|percent|except)\b|[\d%]", text):
            raise Clarify("Please give one definite multiplier per change.")
        text = re.sub(r"\b(twice|twofold)\b", "double", text)
        text = re.sub(r"\bhalf\b", "halve", text)
        text = re.sub(r"\bwhat's\b", "what is", text)
        text = re.sub(r"\b(let's|i'd)\b", "we", text)
        text = re.sub(r"\b(no change|doesn't change)\b", "fixed", text)
    text = re.sub(r"\b(i'm|we're)\b", "i", text)
    text = re.sub(r"\b(won't|don't|doesn't|isn't|didn't|decided against)\b", "not", text)
    text = re.sub(r"\bwithout changing\b", "keep fixed", text)
    text = re.sub(r"\bafter all\b|\binstead(?=[.?! ]*$)", "", text)
    pieces = re.findall(r"[a-z]+|[^\sa-z,.?!]", text)
    items = []
    longest = max((len(key.split()) for key in lexicon), default=1)
    i = 0
    while i < len(pieces):
        for n in range(min(longest, len(pieces) - i), 0, -1):
            phrase = " ".join(pieces[i:i+n])
            if phrase in lexicon:
                items.append(("q", lexicon[phrase]))
                i += n
                break
        else:
            word = pieces[i]
            i += 1
            if word in VERBS:
                items.append(VERBS[word])
                continue
            elif word in WORDS:
                tag = WORDS[word]
            elif tentative and word.isalpha():
                continue
            else:
                raise Clarify(f"I don't recognize '{word}' in a scaling question. Try 'help'.")
            if tag != "skip":
                items.append(("both" if word == "both" else tag, None))
    items = _coordination(items)
    tokens = [IDS[tag] for tag, _ in items]
    names = {i: value for i, (tag, value) in enumerate(items) if tag == "q"}
    factors = {i: value for i, (tag, value) in enumerate(items) if tag in FORMS}
    if not names or len(tokens) > 48:
        raise Clarify("Name the quantity you're asking about and what changes.")
    return Turn(tuple(tokens), names, factors)


def interpret(turn: Turn, roles: dict[int, int], links: dict[int, int | None]) -> Reading:
    targets = [turn.names[i] for i, role in roles.items() if role == TARGET]
    fixed = tuple(turn.names[i] for i, role in roles.items() if role == FIXED)
    bound = sorted(i for i, role in roles.items() if role == BOUND)
    active = sorted(i for i, j in links.items() if j is not None)
    used = [turn.names[i] for i, role in roles.items() if role != OMIT]
    if len(targets) > 1 or len(set(used)) != len(used):
        raise Clarify("Please name a single result and each input once.")
    if len(active) != len(bound):
        raise Clarify("Which change goes with each quantity?")
    # Never discard a change solely on a neural score.
    contrast = {IDS["instead"], IDS["not"]}
    rejected = None in links.values() or OMIT in roles.values()
    if rejected == contrast.isdisjoint(turn.tokens):
        raise Clarify("I can't account for every change. Please rephrase.")
    if fixed and not ({IDS["fixed"], IDS["keep"]} & set(turn.tokens)):
        raise Clarify("Which input stays fixed?")
    if not active:
        raise Clarify("What should double, triple, halve or quadruple?")
    # The admitted fragment has one verb per changed noun, in mention order.
    # Constrain the raw pointer to that unique alignment after null selection.
    changes = {turn.names[j]: turn.factors[i] for i, j in zip(active, bound)}
    return Reading(targets[0] if targets else None, changes, fixed)


def __getattr__(name):
    """Keep old experiment imports working without loading torch for vocabulary."""
    if name in {"Reader", "propose", "offer"}:
        if __package__:
            from . import scale_network
        else:
            import scale_network
        return getattr(scale_network, name)
    raise AttributeError(name)
