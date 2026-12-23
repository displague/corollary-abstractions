"""Bind a measured noun to an observation, separately from the speaker's judgment."""
from dataclasses import dataclass

from experiments.owner_choice import learn
from . import inventory, observer, verbs


@dataclass(frozen=True)
class Observation(observer.Event):
    item: str

    def names(self, include_item):
        return {self.owner, self.box, self.item} if include_item else {self.owner, self.box}


class Candidate(verbs.Candidate):
    def __init__(self, prior, reader, dictionary, counted, method="minilm", *, include_item=True):
        if method not in (*verbs.COLUMNS, "absent", "shuffled", "other"):
            raise ValueError("Unknown dictionary control")
        super().__init__(prior, reader, dictionary, method)
        self.counted = counted
        self.include_item = include_item

    def matches(self, tokens, kind, rows):
        words = {t.casefold() for t in tokens if t.isalpha()}
        return [r for r in rows if r and r.supported and r.kind == kind
                and r.names(self.include_item) <= words]

    def answer(self, tokens, kind):
        matches = self.matches(tokens, kind, self.lines)
        if len(matches) != 1:
            return None
        row, = matches
        self.selected = (row,)
        label = "limit" if kind == "limit" else "current count"
        text = f"The {label} is {row.count}."
        self.last = inventory.Proposal(row.count, kind, text, self.basis(matches),
                                       tuple(line for _, line in row.evidence))
        return text, self.last.basis

    def reply(self, text):
        self.frame = self.judgment = None
        tokens = learn.tokenize(text)
        if not any(t.isdecimal() for t in tokens):
            return observer.Candidate.reply(self, text)
        self.last = self.heard = self.addresses = None
        self.selected = ()
        self.index += 1
        value = observer.digits(tokens, text) if len(tokens) < learn.WIDTH else None
        if value is None:
            return self.advance(None)
        self.frame = f = self.reader(tokens)
        if f.act in ("now", "limit") and f.mine == 0 and f.theirs == 0:
            return self.observe(tokens, text, value)
        if f.act not in ("review_now", "review_limit"):
            return self.advance(None)
        mine, theirs = (f.resolve(tokens, key) for key in ("mine", "theirs"))
        if not mine or not theirs or f.mine == f.theirs:
            return self.advance(None)
        method = "minilm" if self.method == "other" else self.method
        scores = [self.dictionary.score(word, method) for word in (mine, theirs)]
        score = scores[int(self.method == "other")]
        self.judgment = dict(mine=mine, theirs=theirs, scores=scores, used=score)
        matches = self.matches(tokens, f.act[7:], self.lines[-6:])
        if len(matches) != 1 or not score:
            self.advance(None)
            return "I can't tell which figure to use.", f"Your message was “{text}”"
        prior, = matches
        event = observer.Event(self.index, text, prior.kind, "edit", value, prior.owner, None, None,
                               prior.box, self.content(tokens), ((self.index, text),))
        if score < 0:
            self.advance(None)
            return "I'll keep the earlier figure.", self.basis((prior, event))
        return self.replace_fact(event, matches)

    def observe(self, tokens, text, value):
        self.addresses = p = self.counted(tokens)
        positions = (p.owner, p.box, p.item)
        if (p.kind not in ("now", "limit") or not p.n or not tokens[p.n-1].isdecimal()
                or not all(i and tokens[i-1].isalpha() for i in positions)):
            return self.advance(None)
        owner, box, item = (tokens[i-1].casefold() for i in positions)
        if len({owner, box, item}) != 3:
            return self.advance(None)
        event = Observation(self.index, text, p.kind, "assert", value, owner, None, None, box,
                            self.content(tokens), ((self.index, text),), item)
        if any(r and (r.kind, r.owner, r.box, r.item) == (p.kind, owner, box, item)
               for r in self.lines[-6:]):
            return self.advance(None)
        self.heard = event
        self.advance(event)
        label = "limit" if p.kind == "limit" else "current count"
        return f"I read {value} as the {label}.", f"I used your observation “{text}”"
