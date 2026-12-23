"""Direct verb-to-person derivations from Open English WordNet 2025.

Source: https://en-word.net/downloads/english-wordnet-2025-json.zip
License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
ADR 0150 uses this offline evidence only. A pair has a verb sense whose
derivation names a specific noun.person sense. Other members of either
synset do not inherit that link. Person nouns can name either participant
in an action, so this does not identify who performed it. Regular forms
can overgenerate and no sense is selected in context.

Predictions before evaluating: fewer than half the verb-to-noun links
target noun.person, over 10,000 alphabetic surface pairs after inflection,
and at least one verb links to both an agent and a recipient. Expect the
first local build under 5 s and a checked warm lookup under 100 ms.
"""

from __future__ import annotations

from collections import defaultdict
from functools import lru_cache
import hashlib
import io
import json
from os import environ
from pathlib import Path
from zipfile import ZipFile

if __package__:
    from .participant_lexicon import SHA256, _ARCHIVE, _regular
else:
    from participant_lexicon import SHA256, _ARCHIVE, _regular


def _plural(base: str) -> str:
    if base.endswith("y") and len(base) > 1 and base[-2] not in "aeiou":
        return base[:-1] + "ies"
    return base + ("es" if base.endswith(("s", "x", "z", "ch", "sh")) else "s")


@lru_cache(maxsize=1)
def _index(data: bytes, include_people=False):
    # Join on sense keys after reading every shard. Numbered homographs
    # can have different inflections even when their lemmas coincide.
    nouns = {}
    verbs = []
    with ZipFile(io.BytesIO(data)) as archive:
        people = set(json.loads(archive.read("noun.person.json")))
        for name in archive.namelist():
            if not (name.startswith("entries-") and name.endswith(".json")):
                continue
            for lemma, entries in json.loads(archive.read(name)).items():
                if not lemma.isalpha():
                    continue
                base = lemma.lower()
                for pos, entry in entries.items():
                    kind = pos.partition("-")[0]
                    if kind not in ("v", "n"):
                        continue
                    forms = {f.lower() for f in entry.get("form", ()) if f.isalpha()}
                    forms.add(base)
                    if kind == "n":
                        forms.add(_plural(base))
                        for sense in entry["sense"]:
                            if sense["synset"] in people:
                                nouns[sense["id"]] = forms
                    else:
                        forms.update(_regular(base))
                        for sense in entry["sense"]:
                            for target in sense.get("derivation", ()):
                                verbs.append((sense["id"], forms, target))

    links = defaultdict(set)
    for verb_id, forms, target in verbs:
        if target not in nouns:
            continue
        evidence = f"{verb_id}>{target}"
        for verb in forms:
            for noun in nouns[target]:
                links[verb, noun].add(evidence)
    result = {pair: tuple(sorted(links[pair])) for pair in sorted(links)}
    if include_people:
        return result, frozenset(form for forms in nouns.values() for form in forms)
    return result


def _archive():
    path = Path(environ.get("COROLLARY_WORDNET") or _ARCHIVE)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"WordNet SHA-256 mismatch for {path}, expected {SHA256}")
    return data


def index() -> dict[tuple[str, str], tuple[str, ...]]:
    """Return a fresh (lower verb, lower noun) → sorted sense links mapping."""
    return _index(_archive()).copy()


def typed():
    """Include person spellings even without a direct lexical derivation."""
    links, people = _index(_archive(), True)
    return links.copy(), people
