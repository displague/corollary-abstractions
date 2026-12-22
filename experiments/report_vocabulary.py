"""Session-local equivalences. The reader proposes, the store checks the original words."""

from dataclasses import dataclass, replace

from relation_types import NUMERALS


ACTIONS = ("other", "teach", "question", "deny", "uncertain", "report")


@dataclass(frozen=True)
class Lesson:
    act: str
    first: int = -1
    second: int = -1


@dataclass(frozen=True)
class Entry:
    word: str
    familiar: str
    evidence: str


@dataclass(frozen=True)
class Gap:
    index: int


@dataclass(frozen=True)
class Pending:
    text: str
    index: int


def unknown(turn, index, familiar):
    if type(index) is not int or not 0 <= index < len(turn.tokens):
        return False
    word = turn.tokens[index]
    return (word.isalpha() and len(word) <= 48 and word not in NUMERALS
            and word not in familiar and turn.tokens.count(word) == 1)


def occupied(word, store):
    return (any(word in (r.name, r.name+"s", r.unit) for r in store.records.values())
            or bool(store.relations and any(word in (k, k+"s") for k in store.relations.rules))
            or any(word in (f.owner, f.name, f.name+"s", f.unit)
                   for f in store.instances.facts.values()))


class Vocabulary:
    """Keep original text and addresses. Only the report reader sees an equivalent word."""

    def __init__(self, binding):
        self.binding = binding
        self.entries = {}
        self.last = None

    @property
    def full(self):
        return len(self.entries) >= 64

    def consider(self, turn, text, store):
        self.last = None
        if turn.quantities:
            return None
        proposal = self.binding.classify(turn)
        if not isinstance(proposal, Lesson) or proposal.act not in ACTIONS or proposal.act == "other":
            return None
        # Existing classes already have their own stance and attribution reader.
        if (proposal.act != "teach" and self.entries.keys().isdisjoint(turn.tokens)
                and any(name in turn.tokens or name+"s" in turn.tokens for name in store.records)):
            return None
        self.last = proposal
        unchanged = "I haven't changed my vocabulary."
        if proposal.act != "teach":
            reason = {"question": "a question", "deny": "a denial", "report": "a report",
                      "uncertain": "a possible meaning"}[proposal.act]
            return unchanged, f'I read “{text}” as {reason}.'
        i, j = proposal.first, proposal.second
        if type(i) is not int or type(j) is not int or not 0 <= i < j < len(turn.tokens):
            return unchanged, "I couldn't locate both words."
        a, b = turn.tokens[i], turn.tokens[j]
        if (a == b or any(not w.isalpha() or w in NUMERALS or len(w) > 48 for w in (a, b))):
            return unchanged, "I need two different words."
        known = getattr(self.binding.load(), "familiar", frozenset())
        if not isinstance(known, frozenset):
            return unchanged, "I couldn't verify the familiar vocabulary."
        if (a in known) == (b in known):
            return unchanged, "I need one familiar word and one new word."
        word, familiar = (b, a) if a in known else (a, b)
        existing = self.entries.get(word)
        if existing:
            if existing.familiar != familiar:
                return (f"I already have “{word}” as “{existing.familiar}”. I kept the earlier meaning.",
                        f'I used “{existing.evidence}”')
            return f"I already have “{word}” as “{familiar}”.", f'I used “{existing.evidence}”'
        if occupied(word, store):
            return unchanged, "That word already identifies something in this chat."
        if self.full:
            return unchanged, "I can't store more words in this chat."
        self.entries[word] = Entry(word, familiar, text)
        return (f"I'll read “{word}” as “{familiar}” in reports in this chat.", f'I used “{text}”')

    def lookup(self, turn):
        matches = [(i, self.entries[w]) for i, w in enumerate(turn.tokens) if w in self.entries]
        if not matches:
            return turn, None
        if len(matches) != 1:
            return None, None
        i, entry = matches[0]
        tokens = (*turn.tokens[:i], entry.familiar, *turn.tokens[i+1:])
        return replace(turn, tokens=tokens), (i, entry)

    def plural_conflict(self, tokens):
        # A stored label reserves both its name and name+"s". Check the reverse order too.
        # Exact aliases already go through the non-writing path, even when both forms are taught.
        return next((w+"s" for w in tokens
                     if w.isalpha() and w not in self.entries and w+"s" in self.entries), None)
