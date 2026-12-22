"""Offline, empirical noun evidence from Open English WordNet 2025.

Source: https://en-word.net/downloads/english-wordnet-2025-json.zip
License: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/).
The manifest pin and COROLLARY_WORDNET override match participant_lexicon.
We index noun synset members, entry forms and hypernym links. We fold case
and whitespace and propose simple regular plurals on the final word.

Each path is existential across senses, including possible inflections.
A one-ID path means the surfaces can denote the same synset. No path means
no support in this index. A path neither disambiguates the intended sense
nor licenses a verified assertion. Inspect senses() and the IDs when a
word has competing readings. Generated plurals can overgenerate.

Before testing: expect over 80,000 synsets, over 110,000 indexed spellings,
a first local load under 5 s, and a checked warm load under 100 ms. Expect
support for screwdrivers as tools, cellos as instruments, children as
persons and snow leopards as mammals. Expect no path from icebergs to plants.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
from types import MappingProxyType
from zipfile import ZipFile

if __package__:
    from .participant_lexicon import SHA256, _ARCHIVE
else:
    from participant_lexicon import SHA256, _ARCHIVE


def _normalize(surface: str) -> str:
    return " ".join(surface.casefold().split())


def _spellings(surface: str):
    """Exact form plus plausible regular singulars, looked up as whole phrases."""
    word = _normalize(surface)
    yield word
    if not word.endswith("s"):
        return
    # Undo the common -s, -es and consonant-y -> -ies patterns. Some
    # spellings, e.g. -ies, can come from more than one singular ending.
    if not word.endswith(("ss", "xs", "zs", "chs", "shs")):
        yield word[:-1]
    if word.endswith(("ses", "xes", "zes", "ches", "shes", "oes")):
        yield word[:-2]
    if word.endswith("ies") and len(word) > 3 and word[-4] not in "aeiou ":
        yield word[:-3] + "y"


@dataclass(frozen=True, slots=True, eq=False, repr=False)
class NounIndex:
    _forms: Mapping[str, tuple[str, ...]]
    _parents: Mapping[str, tuple[str, ...]]
    _labels: Mapping[str, str]

    def senses(self, surface: str) -> tuple[str, ...]:
        """All candidate noun IDs, independent of the proposed category."""
        return tuple(sorted({
            synset for key in _spellings(surface) for synset in self._forms.get(key, ())
        }))

    def known(self, surface: str) -> bool:
        return bool(self.senses(surface))

    def lemma(self, synset_id: str) -> str:
        """First OEWN member for displaying a path. Retain the ID for provenance."""
        return self._labels[synset_id]

    def path(self, instance_surface: str, category_surface: str) -> tuple[str, ...]:
        """Shortest upward path. Sorted IDs make tied choices reproducible."""
        sources = self.senses(instance_surface)
        targets = set(self.senses(category_surface))
        if not sources or not targets:
            return ()
        seen = set(sources)
        queue = deque((s,) for s in sources)
        while queue:
            trail = queue.popleft()
            if trail[-1] in targets:
                return trail
            for parent in self._parents[trail[-1]]:
                if parent not in seen:
                    seen.add(parent)
                    queue.append((*trail, parent))
        return ()


def _index(data: bytes) -> NounIndex:
    forms = {}
    parents = {}
    labels = {}

    def add(surface, synset):
        key = _normalize(surface)
        old = forms.get(key, ())
        if key and synset not in old:
            forms[key] = (*old, synset)

    with ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if not (name.startswith("noun.") and name.endswith(".json")):
                continue
            for synset, entry in json.loads(archive.read(name)).items():
                labels[synset] = entry["members"][0]
                parents[synset] = tuple(sorted(entry.get("hypernym", ())))
                for member in entry["members"]:
                    add(member, synset)
        for name in archive.namelist():
            if not (name.startswith("entries-") and name.endswith(".json")):
                continue
            for entries in json.loads(archive.read(name)).values():
                for pos, entry in entries.items():
                    if pos.partition("-")[0] != "n":
                        continue
                    for form in entry.get("form", ()):
                        for sense in entry["sense"]:
                            add(form, sense["synset"])
    return NounIndex(MappingProxyType(forms), MappingProxyType(parents), MappingProxyType(labels))


_cache: tuple[str, NounIndex] | None = None


def load() -> NounIndex:
    """Check bytes on every call. Cache only the immutable derived index."""
    global _cache
    path = Path(os.environ.get("COROLLARY_WORDNET") or _ARCHIVE)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != SHA256:
        raise ValueError(f"WordNet SHA-256 mismatch for {path}, expected {SHA256}")
    if _cache is None or _cache[0] != digest:
        _cache = digest, _index(data)
    return _cache[1]
