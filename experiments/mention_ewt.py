"""Offline UPOS examples from UD English EWT r2.19 (CC BY-SA 4.0).

Use basic words joined with spaces, as in owner_replay.counted_ud. Original
spacing and contraction spellings can differ. Ignore multiword ranges and
empty nodes. Keep 1–96 inventory tokens from ASCII sentences and require
each PROPN or VERB to be one alphabetic token. Proper nouns include places
and organizations. Neither tag identifies an owner or an asserted action.
Only train contributes to the verb lookup. Keep dev out of fitting.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re


# Use counted_ud's manifest pins without importing its Torch dependency.
_ROOT = Path(__file__).resolve().parents[1]
_MANIFEST = json.loads((_ROOT / "data_sources/manifest.json").read_bytes())
ARCHIVE = _ROOT / _MANIFEST["archive_dir"] / "ewt"
PINS = {s["id"].removeprefix("ewt-"): s["sha256"] for s in _MANIFEST["sources"]
        if s["id"] in ("ewt-train", "ewt-dev")}
# Case-preserving equivalent of inventory_reader.tokens on ASCII forms.
_TOKEN = re.compile(r"[A-Za-z]+|[0-9]+|[^ \t\n\r]")
_TAGS = {"PROPN": 1, "VERB": 2}


def _sentences(split):
    if split not in PINS:
        raise ValueError("Expected EWT train or dev")
    data = (ARCHIVE / f"en_ewt-ud-{split}.conllu").read_bytes()
    if sha256(data).hexdigest() != PINS[split]:
        raise ValueError(f"Changed EWT {split} archive")
    for block in data.decode("utf-8").replace("\r\n", "\n").split("\n\n"):
        words = []
        for line in block.split("\n"):
            if not line or line.startswith("#"):
                continue
            fields = line.split("\t")
            if len(fields) != 10:
                break
            if re.fullmatch(r"[0-9]+[-.][0-9]+", fields[0]):
                continue
            if fields[0] != str(len(words) + 1):
                break
            words.append(fields[1:4])
        else:
            if words:
                yield words


def examples(split):
    """Yield (tokens, tags) tuples with 0 other, 1 PROPN and 2 VERB (no AUX)."""
    for words in _sentences(split):
        tokens, tags = [], []
        for form, _, upos in words:
            tag = _TAGS.get(upos, 0)
            if not form.isascii() or (tag and not form.isalpha()):
                break
            pieces = _TOKEN.findall(form)
            if not pieces or len(tokens) + len(pieces) > 96:
                break
            tokens.extend(pieces)
            tags.extend([tag] * len(pieces))
        else:
            yield tuple(tokens), tuple(tags)


def verb_forms() -> dict[str, frozenset[str]]:
    """Map forms to all observed lemmas, including each lemma as its own form.

    Validate individual VERB entries even in sentences excluded by examples().
    """
    lookup = defaultdict(set)
    for words in _sentences("train"):
        for form, lemma, upos in words:
            if (upos == "VERB" and form.isascii() and form.isalpha()
                    and lemma.isascii() and lemma.isalpha()):
                lemma = lemma.lower()
                lookup[form.lower()].add(lemma)
                lookup[lemma].add(lemma)
    return {form: frozenset(lemmas) for form, lemmas in lookup.items()}
