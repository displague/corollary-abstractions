"""Small invented OEWN archive. No external data or learned model needed."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from experiments import participant_lexicon as lex


def _verb(*synsets, forms=()):
    return {"sense": [{"synset": s} for s in synsets], "form": forms}


def _fixture(path):
    with ZipFile(path, "w") as z:
        for i, domain in enumerate(lex.DOMAINS):
            z.writestr(domain + ".json", json.dumps({f"{i}-v": {}}))
        z.writestr("entries-a.json", json.dumps({
            "Amble": {
                "v-1": _verb("0-v", "0-v", "1-v", forms=["AMBLEN", "two words"]),
                "v-2": _verb("14-v", forms=["amblo"]),
                "n": {"form": ["other"], "sense": [{"synset": "0-n"}]},
            },
            "amble on": {"v": _verb("5-v")},
            "arch": {"v": _verb("3-v", forms=["amble"])},
            "atom": {"n": {"sense": [{"synset": "1-n"}]}},
        }))
        z.writestr("entries-b.json", json.dumps({
            base: {"v": _verb("2-v")} for base in ("blink", "bury", "buoy", "belie")
        }))


class ParticipantLexiconTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "fixture.zip"
        _fixture(self.path)
        self.env = {}
        overrides = patch.multiple(
            lex, _ARCHIVE=self.path, environ=self.env,
            SHA256=hashlib.sha256(self.path.read_bytes()).hexdigest(),
        )
        overrides.start()
        self.addCleanup(overrides.stop)
        self.addCleanup(lex._index.cache_clear)

    def test_domains_union_only_at_matching_spelling(self):
        table = lex.load()
        self.assertEqual(lex.WIDTH, 15)
        self.assertEqual(lex.DOMAINS, tuple(sorted(set(lex.DOMAINS))))
        for word, vector in table.items():
            self.assertTrue(word.isalpha() and word == word.lower())
            self.assertIsInstance(vector, tuple)
            self.assertEqual(len(vector), 15)
            self.assertTrue(all(type(v) is int and v in (0, 1) for v in vector))
        for word, indices in (
            ("amble", {0, 1, 3, 14}), ("amblo", {14}),
            ("amblen", {0, 1}), ("ambled", {0, 1, 14}),
        ):
            self.assertEqual({i for i, bit in enumerate(table[word]) if bit}, indices)
        self.assertTrue({"atom", "other", "on", "words"}.isdisjoint(table))

    def test_regular_spellings(self):
        table = lex.load()
        for base, forms in {
            "blink": ("blinks", "blinked", "blinking"),
            "arch": ("arches", "arched", "arching"),
            "bury": ("buries", "buried", "burying"),
            "buoy": ("buoys", "buoyed", "buoying"),
            "belie": ("belies", "belied", "belying"),
        }.items():
            for form in forms:
                self.assertEqual(table[form], table[base])
        self.assertIn("ambling", table)
        self.assertTrue({"burys", "ambleed", "ambleing"}.isdisjoint(table))

    def test_override_and_reverification_after_cache_hit(self):
        first = lex.load()
        first.clear()
        self.assertIn("amble", lex.load())
        self.env["COROLLARY_WORDNET"] = str(self.path.with_name("absent.zip"))
        with self.assertRaises(FileNotFoundError):
            lex.load()
        self.env["COROLLARY_WORDNET"] = str(self.path)
        self.path.write_bytes(b"wrong archive")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            lex.load()
