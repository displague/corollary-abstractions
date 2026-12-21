"""Values, positions and spelling shared by the chat and quantity reader."""

from dataclasses import dataclass, replace
import re

if __package__:
    from .word_problem_pairs import _UNSUPPORTED
else:
    from word_problem_pairs import _UNSUPPORTED

LEXICON = {"dozen": 12}
NUM = "<num>"
WIDTH = 128
SLOTS = 10


@dataclass(frozen=True)
class Text:
    words: tuple[str, ...]
    values: tuple[int, ...]

    @property
    def positions(self):
        return tuple(i for i, word in enumerate(self.words) if word == NUM)

    def unit(self, index):
        """One-word surface gloss for inspection, never an input label."""
        p = self.positions[index] + 1
        return self.words[p] if p < len(self.words) and self.words[p] != NUM else ""

    def update(self, slot, value):
        values = list(self.values)
        values[slot] = value
        return replace(self, values=tuple(values))


def parse(raw):
    if len(raw) > 1600 or _UNSUPPORTED.search(raw):
        return None
    words, values = [], []
    for token in re.findall(r"\d+|[^\W\d_]+", raw.casefold()):
        if token.isdecimal() or token in LEXICON:
            if token.isdecimal() and len(token) > 8:
                return None
            values.append(int(token) if token.isdecimal() else LEXICON[token])
            words.append(NUM)
        elif token.isalpha():
            words.append(token)
        else:
            return None
    if len(words) > WIDTH or not 0 < len(values) <= SLOTS:
        return None
    return Text(tuple(words), tuple(values))
