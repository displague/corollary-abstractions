"""Single-token verb features from Open English WordNet 2025 (CC BY 4.0).

Each flag means at least one verb sense belongs to the corresponding OEWN
file. All senses survive. The lookup is empirical and context independent.
Regular spellings supplement OEWN's untagged forms and can overgenerate
for irregular verbs. Consonant doubling relies on the supplied forms.

Predictions before loading the pinned archive: over 25,000 distinct tokens,
all 15 domains represented, at least one ambiguous token, and the two
supplied irregular-form checks retaining their base domains. Expect the
first local load under 3 s and a repeat under 100 ms with the same bytes.

Independent cross-check prediction: every alphabetic member of a verb
synset will carry that file's flag in the entry-derived index.
"""

from __future__ import annotations

import hashlib
import io
import json
from functools import lru_cache
from os import environ
from pathlib import Path
from zipfile import ZipFile


_ROOT = Path(__file__).resolve().parents[1]
_MANIFEST = json.loads((_ROOT / "data_sources/manifest.json").read_bytes())
_SOURCE = next(s for s in _MANIFEST["sources"] if s["id"] == "wordnet-2025-json")
_ARCHIVE = _ROOT / _MANIFEST["archive_dir"] / _SOURCE["filename"]
SHA256 = _SOURCE["sha256"]

# Alphabetic file stems in the pinned archive. Position is the feature index.
DOMAINS = (
    "verb.body", "verb.change", "verb.cognition", "verb.communication",
    "verb.competition", "verb.consumption", "verb.contact", "verb.creation",
    "verb.emotion", "verb.motion", "verb.perception", "verb.possession",
    "verb.social", "verb.stative", "verb.weather",
)
WIDTH = len(DOMAINS)


def _regular(base: str) -> tuple[str, str, str]:
    if base.endswith("y") and len(base) > 1 and base[-2] not in "aeiou":
        return base[:-1] + "ies", base[:-1] + "ied", base + "ing"
    third = base + ("es" if base.endswith(("s", "x", "z", "ch", "sh", "o")) else "s")
    past = base + ("d" if base.endswith("e") else "ed")
    if base.endswith("ie"):
        stem = base[:-2] + "y"
    elif base.endswith("e") and not base.endswith(("ee", "oe", "ye")):
        stem = base[:-1]
    else:
        stem = base
    return third, past, stem + "ing"


@lru_cache(maxsize=1)
def _index(data: bytes) -> dict[str, tuple[int, ...]]:
    # Read only the verb synsets and entry shards. Joining by sense keeps
    # numbered homographs (v-1, v-2, ...) distinct until their forms coincide.
    masks: dict[str, int] = {}
    with ZipFile(io.BytesIO(data)) as archive:
        domains = {
            synset: 1 << i
            for i, name in enumerate(DOMAINS)
            for synset in json.loads(archive.read(name + ".json"))
        }
        for name in archive.namelist():
            if not (name.startswith("entries-") and name.endswith(".json")):
                continue
            for lemma, entries in json.loads(archive.read(name)).items():
                if not lemma.isalpha():
                    continue
                base = lemma.lower()
                for pos, entry in entries.items():
                    if pos.partition("-")[0] != "v":
                        continue
                    mask = 0
                    for sense in entry["sense"]:
                        mask |= domains[sense["synset"]]
                    for word in (base, *_regular(base), *entry.get("form", ())):
                        if word.isalpha():
                            token = word.lower()
                            masks[token] = masks.get(token, 0) | mask

    # Many spellings share the same small set of immutable flag tuples.
    vectors = {
        mask: tuple((mask >> i) & 1 for i in range(WIDTH))
        for mask in set(masks.values())
    }
    return {word: vectors[mask] for word, mask in masks.items()}


def load() -> dict[str, tuple[int, ...]]:
    """Check the archive on every call and return a fresh token mapping."""
    path = Path(environ.get("COROLLARY_WORDNET") or _ARCHIVE)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(f"WordNet SHA-256 mismatch for {path}, expected {SHA256}")
    return _index(data).copy()
