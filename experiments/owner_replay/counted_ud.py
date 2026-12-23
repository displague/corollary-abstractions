"""Offline integer-to-noun supervision from UD English EWT r2.19 (CC BY-SA 4.0).

Use the basic graph's integer-ID words in order. Multiword-token ranges
describe surface spellings of those words and empty nodes are enhanced
annotations. Neither adds a word. Join the forms with spaces, ignoring the
original spacing. Project tokenization may split other words, so the returned
one-based noun address need not equal its CoNLL-U ID.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re

from experiments.owner_choice import learn


ARCHIVE = Path(__file__).resolve().parents[2] / "data_sources" / "archives" / "ewt"
PINS = {
    "train": "fa6b2c9fc048273ee52f9609bcdc5880df366b6b72847e01a353259ea78c2a37",
    "dev": "ebd876f58675824910a380e1c28145739856a0d595fc44851d577d0e7047f356",
}


def _sentence(lines):
    words = []
    for line in lines:
        fields = line.split("\t")
        if len(fields) != 10:
            return "malformed", None
        if re.fullmatch(r"[0-9]+[-.][0-9]+", fields[0]):
            continue
        if fields[0] != str(len(words) + 1):
            return "malformed", None
        words.append(fields)

    forms = [word[1] for word in words]
    tokens = tuple(learn.tokenize(" ".join(forms)))
    if not 0 < len(tokens) < learn.WIDTH:
        return "length", None
    digits = [i for i, token in enumerate(tokens) if token.isdecimal()]
    if len(digits) != 1:
        return "multiple_numbers" if digits else "no_number", None
    # An integer must fill its entire original word. Reject split signs and
    # percent signs too, even when the symbol has its own basic word ID.
    i = digits[0]
    numeric = [word for word in words if word[1].isdecimal()]
    if (len(numeric) != 1 or (i and tokens[i-1] in ("+", "-", "−"))
            or (i+1 < len(tokens) and tokens[i+1] in ("%", "‰", "‱"))):
        return "partial_number", None
    number = numeric[0]
    if number[7] != "nummod":
        return "not_nummod", None
    if not number[6].isdecimal() or not 1 <= int(number[6]) <= len(words):
        return "malformed", None
    head = int(number[6]) - 1
    if words[head][3] != "NOUN" or not forms[head].isalpha():
        return "not_noun", None

    offsets = []
    cursor = 0
    for form in forms:
        pieces = tuple(learn.tokenize(form))
        offsets.append(cursor)
        cursor += len(pieces)
        if (not pieces or tokens[offsets[-1]:cursor] != pieces
                or "".join(pieces) != "".join(form.replace("’", "'").split())):
            return "alignment", None
    if (cursor != len(tokens) or offsets[int(number[0])-1] != i
            or tokens[offsets[head]] != forms[head]):
        return "alignment", None
    return "kept", (tokens, offsets[head] + 1)


def _parse(text):
    rows = []
    counts = Counter(kept=0)
    for block in text.replace("\r\n", "\n").split("\n\n"):
        lines = [s for s in block.split("\n") if s and not s.startswith("#")]
        if lines:
            reason, row = _sentence(lines)
            counts[reason] += 1
            if row is not None:
                rows.append(row)
    return rows, dict(counts)


def load(split):
    """Read one pinned split. Fit on train only and reserve dev for evaluation."""
    if split not in PINS:
        raise ValueError("Expected EWT train or dev")
    data = (ARCHIVE / f"en_ewt-ud-{split}.conllu").read_bytes()
    if sha256(data).hexdigest() != PINS[split]:
        raise ValueError(f"Changed EWT {split} archive")
    return _parse(data.decode("utf-8"))
