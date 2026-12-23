"""Learn turn intent and pointers. Keep literal spellings, values and spans external."""

from collections import Counter
from dataclasses import dataclass
from functools import lru_cache
import re

import torch
from torch import nn

from external_rates import NUMBERS, UNSUPPORTED
from people_fit import common, SLOTS
from portion_fit import Reader as Backbone, SEEDS
from word_problem_pairs import _UNSUPPORTED

WIDTH = 56
OWNERS = ("group", "user", "assistant", *SLOTS)
ACTIONS = ("skip", "pair", "replace_pair", "hold", "revise", *("ask:"+x for x in OWNERS))
TAGS = ("other", "term", "unit", *OWNERS)
WORD = re.compile(r"\d+|[^\W\d_]+|[?]")
FORMAT = "deferred-relation-v1"


@dataclass(frozen=True)
class Literal:
    index: int
    value: int
    span: tuple[int, int]


@dataclass(frozen=True)
class Line:
    raw: str
    words: tuple
    tokens: tuple
    names: tuple
    numbers: tuple

    def owner(self, key):
        if key in SLOTS:
            pos = SLOTS.index(key)
            return "name:"+self.names[pos] if pos < len(self.names) else None
        return key if key in OWNERS else None


@lru_cache(maxsize=1)
def english():
    import mention_ewt
    counts = Counter(word.casefold() for sent in mention_ewt._sentences("train")
                     for word, _, pos in sent if pos != "PROPN")
    return frozenset(word for word, n in counts.items() if n >= 25)


def scan(raw, units=()):
    """No scoring labels or hand-authored phrase features. Preserve case for name discovery."""
    if len(raw) > 1600 or _UNSUPPORTED.search(raw):
        return None
    matches = list(WORD.finditer(raw))
    if not 0 < len(matches) <= WIDTH:
        return None
    words = tuple(m[0].casefold() for m in matches)
    names, tokens, numbers = {}, [], []
    for i, (word, match) in enumerate(zip(words, matches, strict=True)):
        if word in UNSUPPORTED:
            return None
        if word.isdecimal() or word in NUMBERS:
            if len(word) > 8 or (numbers and numbers[-1].index+1 == i):
                return None
            value = int(word) if word.isdecimal() else NUMBERS[word]
            numbers.append(Literal(i, value, match.span()))
            token = "<num>"
        elif word in units:
            token = "<bound>"
        elif len(word) > 1 and match[0].istitle() and word not in common():
            if word not in names:
                if len(names) == len(SLOTS):
                    return None
                names[word] = SLOTS[len(names)]
            token = names[word]
        elif word in english() or word == "?":
            token = word
        else:
            token = "<plural>" if word.endswith("s") else "<word>"
        tokens.append(token)
    return Line(raw, words, tuple(tokens), tuple(names), tuple(numbers))


def encode(line, vocab):
    return [vocab.get(t, 1) for t in line.tokens]+[0]*(WIDTH-len(line.tokens))


class Reader(Backbone):
    def __init__(self, vocab):
        super().__init__(vocab)
        self.action = nn.Linear(40, len(ACTIONS))
        self.roles = nn.Linear(40, len(TAGS))


@dataclass(frozen=True)
class Decision:
    kind: str
    links: tuple = ()  # (literal, role or resolved owner)
    units: tuple = ()  # raw token addresses
    target: str | None = None


SKIP = Decision("skip")


def decode(line, action, tags):
    if action == "skip":
        return SKIP
    units = tuple(i for i, w in enumerate(line.words) if w.isalpha()
                  and line.tokens[i] != "<num>" and tags[i] == "unit")
    if action.startswith("ask:"):
        target = line.owner(action[4:])
        return Decision("ask", target=target, units=units) if target and not line.numbers else SKIP
    links = []
    for n in line.numbers:
        label = tags[n.index]
        if label == "other":
            continue
        role = "term" if label == "term" else line.owner(label)
        if role is None:
            return SKIP
        links.append((n, role))
    if action in ("pair", "replace_pair"):
        if len(links) != 2 or any(role != "term" for _, role in links) or len(units) != 2:
            return SKIP
    elif action in ("hold", "revise"):
        if not links or any(role == "term" for _, role in links):
            return SKIP
        units = ()
    else:
        return SKIP
    return Decision(action, tuple(links), units)


def constrain(line, action, scores, tags):
    """Decode the best positive unit pointer on each side of a two-literal pair."""
    if action not in ("pair", "replace_pair") or len(line.numbers) != 2:
        return tags
    left, right = (n.index for n in line.numbers)
    out = ["other"]*len(tags)
    for index, stop in ((left, right), (right, len(tags))):
        candidates = [i for i in range(index+1, stop)
                      if line.words[i].isalpha() and line.tokens[i] not in SLOTS]
        if not candidates:
            return ()
        gains = scores[candidates, TAGS.index("unit")]-scores[candidates, TAGS.index("other")]
        if gains.max() <= 0 or (gains == gains.max()).sum() != 1:
            return ()
        out[index] = "term"
        out[candidates[gains.argmax().item()]] = "unit"
    return tuple(out)


@torch.inference_mode()
def vote(readers, line, constrained=True):
    x = torch.tensor([encode(line, readers[0].vocab)])
    votes = []
    for model in readers:
        action, tags = model(x)
        a = action[0]
        t = tags[0, :len(line.tokens)]
        if not torch.isfinite(a).all() or not torch.isfinite(t).all():
            raise ValueError("Non-finite pointer scores")
        if (a == a.max()).sum() != 1 or ((t == t.amax(1, True)).sum(1) != 1).any():
            votes.append(SKIP)
            continue
        action = ACTIONS[a.argmax().item()]
        tags = tuple(TAGS[i] for i in t.argmax(-1).tolist())
        if constrained:
            tags = constrain(line, action, t, tags)
        votes.append(decode(line, action, tags) if tags else SKIP)
    choice, count = Counter(votes).most_common(1)[0]
    return choice if count*2 > len(readers) else SKIP
