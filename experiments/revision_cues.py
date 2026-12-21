"""Two active changes, one possible withdrawal. No equations or learned vocabulary."""

from fractions import Fraction
import re

from natural_language import ALIASES
from scale_reader import VERBS

# Distinguish a reference to a multiplier from an instruction to apply it.
_GROUPS = {
    "undo": "undo ignore disregard cancel withdraw remove drop scratch forget scrap retract ditch nix reverse erase abandon skip omit exclude lose",
    "back": "back revert reset restore return original normal baseline usual initial previous",
    "same": "same unchanged constant steady fixed identical untouched alone unaltered unmodified stable",
    "hold": "keep keeping leave leaving remains remained stays stayed hold holding kept still",
    "only": "only just solely exclusively",
    "change": "changes changed change changing increased decreased increase decrease extra new revised modified",
    "no": "not no never without hasn't haven't didn't doesn't isn't weren't wasn't don't wouldn't can't",
    "unknown": "either one something someone which unsure sure maybe undecided unclear forgot remember whether or",
    "both": "both neither everything all",
    "split": "but and while except however instead though",
    "question": "how what would will does could is",
    "request": "make give add subtract multiply divide cut raise reduce set lower",
    "other": "other",
}
WORD = {w: tag for tag, words in _GROUPS.items() for w in words.split()}
ROLES = ("a", "b")
FLIP = {"a": "b", "b": "a", "fa": "fb", "fb": "fa"}
TAGS = tuple(sorted(set(WORD.values()) | {"a", "b", "fa", "fb", "amount", "word", "end"}))
WORDS = re.compile(r"[a-z]+(?:'[a-z]+)?|\d+(?:\.\d+)?|[.?!,;:/%+-]")
PHRASES = {
    "never mind": "undo", "take back": "undo", "leave out": "undo",
    "after all": "word", "just as": "word", "only one": "unknown",
    "get rid of": "undo", "as before": "same", "as it was": "same",
    "back to normal": "back", "as is": "same",
    "didn't change": "same", "hasn't changed": "same", "no change": "same",
    "not sure": "unknown", "don't know": "unknown",
}
DESCRIPTIONS = {
    "as fast": "speed", "just as fast": "speed", "same speed": "speed", "as far": "distance",
    "as wide": "width", "as tall": "height", "as heavy": "mass",
    "as much time": "time",
}


def encode(text, changes, lexicon=None):
    """Identify local roles using only the last accepted plan and its lexicon."""
    if len(changes) != 2 or not 0 < len(text) <= 500:
        return ()
    keys = list(changes)
    aliases = {**ALIASES, **(lexicon or {}), **{k: k for k in keys}}
    lookup = {tuple(name.split()): ROLES[keys.index(k)]
              for name, k in aliases.items() if k in changes}
    lookup.update({tuple(name.split()): "same " + ROLES[keys.index(k)]
                   for name, k in DESCRIPTIONS.items() if k in changes})
    lookup.update({tuple(k.split()): v for k, v in PHRASES.items()})
    n = max(map(len, lookup))
    words = WORDS.findall(text.casefold().replace("’", "'"))
    seq = []
    i = 0
    while i < len(words):
        w = words[i]
        for j in range(min(len(words), i+n), i, -1):
            key = tuple(words[i:j])
            if key in lookup:
                seq.extend(lookup[key].split())
                i = j
                break
        else:
            if w in VERBS and w.endswith(("ing", "ed")):
                ids = [index for index, v in enumerate(changes.values())
                       if Fraction(v) == VERBS[w][1]]
                tag = "f" + ROLES[ids[0]] if len(ids) == 1 else "amount"
            elif w in VERBS or w in {"twice", "thrice", "half", "more", "less", "percent"} or w[0].isdigit():
                tag = "amount"
            elif w in ".?!,;:":
                tag = "split"
            else:
                tag = WORD.get(w, "word")
            if tag != "word" or not seq or seq[-1] != "word":
                seq.append(tag)
            i += 1
    return tuple(seq) if len(seq) <= 64 else ()


def flip(seq):
    return tuple(FLIP.get(t, t) for t in seq)


def refs(seq):
    return {t[-1] for t in seq if t in FLIP}


def single(seq):
    named = refs(seq)
    return next(iter(named)) if len(named) == 1 else None


def rule(seq):
    """Resolve the operation in each clause, then require a single consistent plan."""
    if set(seq) & {"unknown", "both", "request", "amount", "no", "other"}:
        return None
    if single(seq) and "same" in seq and not set(seq) & {"only", "undo", "change"}:
        return single(seq)
    choices = set()
    for clause in " ".join(seq).split("split"):
        terms = clause.split()
        names = refs(terms)
        cues = set(terms)
        if not names:
            if cues & {"undo", "back", "same"}:
                return None
            continue
        if len(names) != 1:
            return None
        name, = names
        restore = bool(cues & {"undo", "back", "same"})
        retain = bool("only" in cues or ("hold" in cues and ("change" in cues or "f"+name in cues)))
        if restore and retain and "only" in cues and "undo" not in cues:
            return None
        if restore:
            choices.add(name)
        elif retain:
            choices.add(FLIP[name])
        else:
            return None
    return next(iter(choices)) if len(choices) == 1 else None
