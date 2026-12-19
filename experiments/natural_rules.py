"""Deterministic competitor for the anonymized conversational reader.

Only token positions and grammatical cues enter. A rejection takes the next
change or bare argument in its clause. A correction supersedes the preceding
change. Positive changes take distinct arguments in mention order, preferring
local arguments and the side implied by the verb. No law names or magnitudes.

Predictions written before running the tests: a nearest-quantity policy will
fail on contrast and correction. This binder should distinguish rejection of
a verb from rejection of a bare quantity, and make the same attachments after
inserting filler words. These are construction checks. Natural accuracy needs
independent questions. Long-range references and wider negation remain risks.
"""

from __future__ import annotations

from functools import lru_cache


_VERBS = {"F", "G", "P", "S"}
_REJECT = {"NOT", "DROP", "INSTEAD"}
_BREAKS = {"SEP", "AND", "BUT", "CORRECT", "ASK"} | _REJECT


def _phrase(tokens, start):
    """First quantity and/or verb following a rejection in a single clause."""
    phrase = []
    for i in range(start, len(tokens)):
        word = tokens[i]
        if word in _BREAKS:
            break
        if word in _VERBS or word == "Q":
            if phrase and (tokens[phrase[0]] == "Q") == (word == "Q"):
                break
            phrase.append(i)
            if len(phrase) == 2:
                break
    return phrase


def _scope(tokens, verbs):
    omitted, fixed = set(), set()
    for i, cue in enumerate(tokens):
        if cue in _REJECT:
            phrase = _phrase(tokens, i + 1)
            omitted.update(phrase)
            # "Double X. Forget that." points back, unlike "forget X".
            if cue == "DROP" and not phrase:
                before = [v for v in verbs if v < i]
                if before:
                    omitted.add(before[-1])
        elif cue == "CORRECT":
            # "actually" at the beginning introduces no retraction. A
            # postposed "actually" by itself supplies no replacement either.
            before = [v for v in verbs if v < i]
            if before and verbs[-1] > i:
                omitted.add(before[-1])
        elif cue in {"HOLD", "FIX"}:
            # Prefer the direct object in "keep X fixed" and the subject
            # in "X remains fixed". A verb starts a separate attachment.
            for direction in (1, -1):
                j = i + direction
                while 0 <= j < len(tokens) and tokens[j] in {"BE", "AUX", "HOLD", "FIX"}:
                    j += direction
                if 0 <= j < len(tokens) and tokens[j] == "Q":
                    fixed.add(j)
                    break
    return omitted, fixed


def bind(tokens: tuple[str, ...]) -> dict[int, int] | None:
    """Map active change indices to quantity indices. Abstain on a tie."""
    # Keep index arithmetic independent of uninterpreted filler.
    positions = [i for i, t in enumerate(tokens) if t != "OTHER"]
    words = [tokens[i] for i in positions]
    verbs = [i for i, t in enumerate(words) if t in _VERBS]
    nouns = [i for i, t in enumerate(words) if t == "Q"]
    omitted, fixed = _scope(words, verbs)
    active = [i for i in verbs if i not in omitted]
    if not active:
        return None

    # An explicitly rejected *verb* may share its sole argument with the
    # replacement ("instead of doubling X, triple it"). A bare rejection
    # cannot supply an argument on its own.
    if len(nouns) == 1 and any(v in omitted for v in verbs):
        omitted.discard(nouns[0])
    nouns = [i for i in nouns if i not in omitted | fixed]
    if len(nouns) < len(active):
        return None

    def penalty(v, q):
        between = words[min(v, q)+1:max(v, q)]
        boundaries = sum(t in _BREAKS or t in _VERBS or t == "T" for t in between)
        # "I doubled X" and "X was doubled" have opposite voice.
        subject_first = words[v] in {"P", "S"}
        if v and words[v-1] == "I":
            subject_first = False
        elif v and words[v-1] in {"AUX", "BE"}:
            subject_first = True
        return boundaries, int((q < v) != subject_first), len(between)

    @lru_cache(None)
    def assign(k, start):
        # Dynamic programming over increasing assignments. A null path
        # propagates a tied optimum even if an earlier pairing is unique.
        if k == len(active):
            return (0, 0, 0), ()
        best, path = None, None
        end = len(nouns) - (len(active) - k) + 1
        for j in range(start, end):
            tail, rest = assign(k + 1, j + 1)
            cost = tuple(a + b for a, b in zip(penalty(active[k], nouns[j]), tail))
            if best is None or cost < best:
                best = cost
                path = None if rest is None else (nouns[j], *rest)
            elif cost == best:
                path = None
        return best, path

    _, selected = assign(0, 0)
    if selected is None:
        return None
    return {positions[v]: positions[q] for v, q in zip(active, selected)}
