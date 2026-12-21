"""Guard against dropping a multiplier's base or its governing clause."""
import re

from natural_language import ALIASES, _entities
from scale_reader import VERBS

# Return a question, a single name to offer for restoration, or neither.
BASE = "Should I apply the change to the original value or to the revised value?"
AMBIGUOUS = "Which values should I keep, and which should go back to their original amounts?"
OPERATIONS = "|".join(VERBS)
REVISED = re.compile(rf"\b(?:{OPERATIONS}|cut|reduce|increase|decrease|scale|multiply|divide)"
                      r" (?:the |that |this |my |our )?(?:new|changed|revised|updated|resulting)\b")
EXCLUSIVE = re.compile(r"\ball (?:i|we|you) (?:did|changed|do|change) (?:is|was)\b")
REJECT = re.compile(r"\b(?:ignore|disregard|forget|scratch|undo|cancel) (?:what .+? about |the part about )")
VETO = re.compile(r"\b(?:not|never|don't|didn't|except|unless|instead|either|or|maybe|why|"
                  r"what was|what is|what's|explain|how much|remind me|percent)\b|[%\d]")


def eligible(text, lexicon, library, output, active):
    """Keep information requests, new formulas and explicit bases with the scanner."""
    if len(text) > 500 or re.search(
        r"\b(?:what was|tell me|remind me|explain|why)\b"
        r"|\b(?:how much|what is|what's) (?:the |my |its )?(?:original|usual|initial)\b", text
    ):
        return False
    if re.search(r"\b(?:increase|decrease|reduce|raise|lower|cut|change|multiply|divide|scale|"
                 r"double|triple|halve|quadruple) (?:the |its |my )?(?:original|usual|initial)\b"
                 r"|\b(?:times|twice|half|of|by|than|from|over|below|above) (?:the |its |my )?"
                 r"(?:original|usual|initial)\b", text):
        return False
    return not any(name in library and name != output and name not in active
                   and re.search(rf"\b{re.escape(alias)}\b", text)
                   for alias, name in _entities(text, lexicon).items())


def inspect(text, active, lexicon):
    """A mixed correction must account for the amount as well as the name.

    This narrow guard runs only on two accepted changes. It cannot authorize
    a direct edit. The normal reader remains responsible for fresh questions.
    """
    if len(active) != 2 or not 0 < len(text) <= 500:
        return None, None
    vocab = {**ALIASES, **lexicon, **{k: k for k in active}}
    names = {k: v for k, v in vocab.items() if v in active and re.search(rf"\b{re.escape(k)}\b", text)}
    if not names:
        return None, None
    term = "(?:" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + ")"
    if REVISED.search(text):
        return BASE, None
    # "Half the original amount" specifies a base, not a withdrawal.
    return_to = rf"(?:original |usual |initial |unchanged |baseline |back to (?:the )?)({term})\b"
    restores = {names[k] for k in re.findall(rf"\b{return_to}", text)}
    restores.update(names[k] for k in re.findall(
        rf"\b({term}) (?:back to normal|back to (?:its |the )?original value|stays put)\b", text))
    only = EXCLUSIVE.search(text)
    rejected = REJECT.search(text)
    if not (restores or only or rejected):
        return None, None
    amounts = re.findall(rf"\b(?:{OPERATIONS}|twice|thrice|half|more|less)\b", text)
    if VETO.search(text) or len(restores) > 1:
        return (AMBIGUOUS, None) if amounts or only or rejected else (None, None)

    # A factor in a rejected clause describes a previous change. Check its
    # value too. A mismatched factor could identify a different input.
    retained = set()
    linked = 0
    for hit in re.finditer(rf"\b(?:({OPERATIONS}) (?:the )?({term})|({term}) ({OPERATIONS}))\b", text):
        verb, name = hit[1] or hit[4], names[hit[2] or hit[3]]
        if active[name] != VERBS[verb][1]:
            return AMBIGUOUS, None
        if rejected and hit.start() >= rejected.end():
            restores.add(name)
        else:
            retained.add(name)
        linked += 1
    if linked != len(amounts) or (only and len(retained) != 1):
        return AMBIGUOUS, None
    if only:
        restores.update(active.keys() - retained)
    if len(restores) != 1 or retained & restores or (rejected and not retained):
        return AMBIGUOUS, None
    return None, next(iter(restores))
