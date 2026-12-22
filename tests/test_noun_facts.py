"""Small synthetic WordNet shards, independent of the local archive."""

import hashlib
import io
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from zipfile import ZipFile

experiments = Path(__file__).resolve().parents[1] / "experiments"
with patch.object(sys, "path", [str(experiments), *sys.path]):
    import noun_facts as facts


def _archive():
    data = io.BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr("noun.Tops.json", json.dumps({
            "r": {"members": ["being"]},
            "a": {"members": ["creature", "life form"], "hypernym": ["r"]},
            "b": {"members": ["device"], "hypernym": ["r"]},
        }))
        archive.writestr("noun.test.json", json.dumps({
            "c": {"members": ["sky fox", "flutter"], "hypernym": ["a"]},
            "d": {"members": ["flutter"], "hypernym": ["e"]},
            "e": {"members": ["ferry"], "hypernym": ["b"]},
            "f": {"members": ["pendant"], "hypernym": ["b", "a"]},
            "g": {"members": ["wing"], "mero_part": ["c"], "hypernym": ["h"]},
            "h": {"members": ["tip"], "hypernym": ["g"]},
        }))
        archive.writestr("entries-s.json", json.dumps({
            "sky fox": {
                "n-1": {"form": ["skies fox"], "sense": [{"synset": "c"}]},
                "v": {"form": ["sky foxed"], "sense": [{"synset": "v"}]},
            },
        }))
        archive.writestr("verb.test.json", json.dumps({"v": {"members": ["fluttered"]}}))
    return data.getvalue()


class NounFactsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = facts._index(_archive())

    def test_multiword_spelling_plurals_and_noun_only_forms(self):
        for spelling in (" SKY  foxes ", "sky fox", "skies fox"):
            self.assertTrue(self.index.known(spelling))
            self.assertEqual(self.index.path(spelling, "life forms"), ("c", "a"))
        self.assertEqual(self.index.path("ferries", "devices"), ("e", "b"))
        self.assertEqual(self.index.path("life form", "creature"), ("a",))
        for spelling in ("fox", "sky foxed", "fluttered", "", "new sky fox"):
            self.assertFalse(self.index.known(spelling))

    def test_preserve_ambiguity_and_find_shortest_supported_sense(self):
        self.assertEqual(self.index.senses("flutters"), ("c", "d"))
        self.assertEqual(self.index.path("flutter", "devices"), ("d", "e", "b"))
        path = self.index.path("flutter", "being")
        self.assertEqual(path, ("c", "a", "r"))
        self.assertEqual([self.index.lemma(i) for i in path], ["sky fox", "creature", "being"])
        self.assertEqual(self.index.path("pendant", "being"), ("f", "a", "r"))

    def test_no_reverse_links_parts_unknowns_or_cycle_loops(self):
        self.assertEqual(self.index.path("being", "sky fox"), ())
        self.assertEqual(self.index.path("wing", "sky fox"), ())
        self.assertEqual(self.index.path("wing", "being"), ())
        self.assertEqual(self.index.path("wing", "tip"), ("g", "h"))
        self.assertEqual(self.index.path("sky fox", "missing"), ())
        self.assertEqual(self.index.path("missing", "missing"), ())

    def test_pin_checked_before_every_cache_hit(self):
        raw = _archive()
        with (
            patch.object(facts, "_cache", None),
            patch.object(facts, "SHA256", hashlib.sha256(raw).hexdigest()),
            # A full environment restore can drop empty Git settings from
            # later child processes on Windows. Isolate only the lookup.
            patch.object(facts, "os", environ={"COROLLARY_WORDNET": "test.zip"}),
            patch.object(facts.Path, "read_bytes", side_effect=[raw, raw, raw + b"!"]),
        ):
            self.assertIsNot(facts.os.environ, os.environ)
            index = facts.load()
            self.assertIs(facts.load(), index)
            with self.assertRaises(TypeError):
                index._forms["poison"] = ("c",)
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch for test.zip"):
                facts.load()


if __name__ == "__main__":
    unittest.main()
