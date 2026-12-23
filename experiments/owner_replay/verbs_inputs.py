"""Post-freeze input diagnostics. Supplied addresses never enter a reader or Chat."""

from collections import Counter
from dataclasses import dataclass
from itertools import product
from math import isfinite

from experiments.owner_choice import learn
from . import verbs
from .observer_loss import CONTRASTS


def _family(past):
    """Inflections of the training contrasts only, including the two irregular participles."""
    if past.endswith("ied"):
        base = past[:-3] + "y"
        return {base, past, past[:-1] + "s", base + "ing"}
    silent_e = {"disputed", "challenged", "demonstrated", "refuted", "proved", "disproved", "endorsed"}
    base = past[:-1] if past in silent_e else past[:-2]
    forms = {base, past, base + ("es" if base.endswith("sh") else "s"), past[:-2] + "ing"}
    if past.endswith("proved"):
        forms.add(base + "n")
    return forms


TRAINING = {form for pair in CONTRASTS for past in pair for form in _family(past)}
ROLES = ("mine", "theirs")
METHODS = (*verbs.COLUMNS, "shuffled")


@dataclass(frozen=True)
class _Branch:
    text: str
    tokens: tuple
    encoded: tuple
    mine: int
    theirs: int

    def sizes(self):
        numbers = tuple(int(t) for t in self.tokens if t.isdecimal())
        return dict(numbers=len(numbers), numerals=numbers,
                    punctuation=sum(not t.isalnum() for t in self.tokens),
                    tokens=len(self.tokens), words=len(self.text.split()), characters=len(self.text))


def _branches(row, key, vocab):
    branches = {}
    for text, label in zip(row["branches"], key["branches"], strict=True):
        tokens = tuple(learn.tokenize(text))
        signs = label["user"], label["other"]
        places = label["mine"], label["theirs"]
        if (not all(type(x) is bool for x in signs) or signs in branches or places[0] == places[1]
                or not all(type(i) is int and 1 <= i <= len(tokens) and tokens[i-1].isalpha() for i in places)):
            raise ValueError("Invalid speaker judgments or addresses")
        branches[signs] = _Branch(text, tokens, learn.encode(tokens, vocab, "words"), *places)
    if len(branches) != 4:
        raise ValueError("Expected all four crossed judgments")
    return branches


def _score():
    return dict(hits=0, wrong=0, ties=0, misses=0)


def _record(counts, value, truth):
    if value is None:
        counts["misses"] += 1
    elif not isfinite(value):
        raise ValueError("Invalid lexical score")
    elif value == 0:
        counts["ties"] += 1
    else:
        counts["hits" if (value > 0) == truth else "wrong"] += 1


def _pair(a, b, pairs, shortcuts):
    """Compare approval to rejection with the other person's judgment fixed."""
    pairs["total"] += 1
    pairs["collapsed"] += a.encoded == b.encoded
    pairs["same_ids"] += a.encoded[0] == b.encoded[0]
    common = 0
    for x, y in zip(reversed(a.tokens), reversed(b.tokens)):
        if x != y:
            break
        common += 1
    lengths = pairs["shared_tail_tokens"]
    lengths[str(common)] = lengths.get(str(common), 0) + 1
    # Exclude trivial common sentence-final punctuation from suffix evidence.
    suffix = a.tokens[a.mine:]
    pairs["same_after_user"] += suffix == b.tokens[b.mine:] and any(t.isalpha() for t in suffix)
    pairs["same_from_other"] += a.tokens[a.theirs-1:] == b.tokens[b.theirs-1:]
    sizes = b.sizes()
    for name, yes in a.sizes().items():
        no = sizes[name]
        bucket = shortcuts.setdefault(name, dict(larger=0, smaller=0, ties=0))
        bucket["larger" if yes > no else "smaller" if yes < no else "ties"] += 1


def _swap(a, b, swaps):
    """The two disagreement branches may just exchange the two subjects."""
    swaps["total"] += 1
    if (a.mine, a.theirs) != (b.theirs, b.mine):
        return
    swaps["reversed_roles"] += 1
    if len(a.tokens) != len(b.tokens):
        return
    left, right = ([t.casefold() for t in x.tokens] for x in (a, b))
    if any(left[i-1] != right[i-1] for i in (a.mine, a.theirs)):
        return
    swaps["fixed_verbs"] += 1
    changes = [(x, y) for x, y in zip(left, right, strict=True) if x != y]
    if len(changes) == 2 and changes[0] == changes[1][::-1] and all(w.isalpha() for w in changes[0]):
        swaps["exact"] += 1


def audit(rows, keys, vocab, dictionary):
    """Count each review once. Last and other controls use supplied polarity, never a model decision."""
    stories = set()
    forms = {r: Counter() for r in ROLES}
    slots = {r: dict(retained=0, dictionary=0) for r in ROLES}
    joint = dict(retained=0, dictionary=0)
    pairs = dict(total=0, collapsed=0, same_ids=0, same_after_user=0, same_from_other=0,
                 shared_tail_tokens={})
    swaps = dict(total=0, reversed_roles=0, fixed_verbs=0, exact=0)
    shortcuts = {}
    blind = {name: _score() for name in ("keep", "replace", "other", "last")}
    crossed = {f"user_{int(u)}_other_{int(o)}": dict(total=0, user_last=0)
               for u, o in product((False, True), repeat=2)}
    positions = {m: {r: _score() for r in (*ROLES, "last")} for m in METHODS}

    for row, key in zip(rows, keys, strict=True):
        if row["id"] != key["id"] or row["id"] in stories:
            raise ValueError("Unmatched or repeated story")
        stories.add(row["id"])
        branches = _branches(row, key, vocab)
        for sign in (False, True):
            _pair(branches[True, sign], branches[False, sign], pairs, shortcuts)
        _swap(branches[True, False], branches[False, True], swaps)
        for (user, other), b in branches.items():
            user_last = b.mine > b.theirs
            group = crossed[f"user_{int(user)}_other_{int(other)}"]
            group["total"] += 1
            group["user_last"] += user_last
            for control, decision in (("keep", False), ("replace", True), ("other", other),
                                      ("last", user if user_last else other)):
                _record(blind[control], 1 if decision else -1, user)
            words = [b.tokens[p-1].casefold() for p in (b.mine, b.theirs)]
            retained = [b.encoded[0][p] > learn.NULL for p in (b.mine, b.theirs)]
            for role, word, known in zip(ROLES, words, retained, strict=True):
                forms[role][word] += 1
                slots[role]["retained"] += known
                slots[role]["dictionary"] += word in dictionary.rows
            joint["retained"] += all(retained)
            joint["dictionary"] += all(w in dictionary.rows for w in words)
            for method, scores in positions.items():
                mine, theirs = (dictionary.score(w, method) for w in words)
                _record(scores["mine"], mine, user)
                _record(scores["theirs"], theirs, other)
                _record(scores["last"], mine if user_last else theirs, user)
    if not stories:
        raise ValueError("No stories to audit")
    for role, counts in forms.items():
        overlap = sorted(TRAINING & counts.keys())
        slots[role].update(distinct=len(counts), training_hits=sum(counts[w] for w in overlap),
                           training_forms=overlap)
    joint["distinct"] = len(forms["mine"].keys() | forms["theirs"].keys())
    return dict(stories=len(stories), branches=4*len(stories), slots=slots, joint=joint,
                pairs=pairs, swaps=swaps, shortcuts=shortcuts, blind=blind, crossed=crossed,
                positions=positions)
