"""Synthetic sense joins and an optional check against the pinned OEWN."""

import hashlib
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from experiments import role_derivations as roles


def _entry(key, synset, *targets, forms=()):
    sense = {"id": key, "synset": synset, "derivation": targets}
    return {"sense": [sense], "form": forms}


def _fixture():
    data = io.BytesIO()
    with ZipFile(data, "w") as archive:
        archive.writestr("noun.person.json", json.dumps({"person": {}}))
        archive.writestr("entries-a.json", json.dumps({
            "Amble": {
                "v-1": _entry("v2", "move", "n", "n", "thing", "phrase",
                              forms=["AMBLEN", "amble on"]),
                "v-2": _entry("v1", "move", "other", forms=["amblo"]),
                "a": _entry("adj", "state", "n", forms=["amblish"]),
            },
            "Amble in": {"v": _entry("multi", "move", "n", forms=["enter"])},
            "Arch": {"v": _entry("v3", "move", "coach")},
            "Aid": {"v": _entry("v4", "move", "deputy")},
        }))
        archive.writestr("entries-b.json", json.dumps({
            "Bod": {
                "n-1": _entry("n", "person", forms=["BODEN", "two words"]),
                "n-2": _entry("other", "person", forms=["bodi"]),
            },
            "Bystander": {"n": _entry("synonym", "person")},
            "Body": {
                "n-1": _entry("thing", "object"),
                "n-2": _entry("human", "person"),
            },
            "Big bod": {"n": _entry("phrase", "person", forms=["chief"])},
            "Coach": {"n": _entry("coach", "person")},
            "Deputy": {"n": _entry("deputy", "person")},
        }))
    return data.getvalue()


class DerivationTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(roles._index.cache_clear)

    def test_keep_exact_senses_and_their_own_forms_across_shards(self):
        links = roles._index(_fixture())
        duplicate, people = roles._index(_fixture(), True)
        self.assertEqual(duplicate, links)
        self.assertTrue({"body", "bod", "bodies", "bystander"} <= people)
        self.assertFalse({"thing", "chief", "two words"} & people)
        self.assertEqual(links["amble", "bod"], ("v1>other", "v2>n"))
        self.assertEqual(links["ambling", "bods"], links["amble", "bod"])
        self.assertEqual(links["amblen", "boden"], ("v2>n",))
        self.assertEqual(links["amblo", "bodi"], ("v1>other",))
        self.assertNotIn(("amblo", "boden"), links)
        self.assertNotIn(("amblen", "bodi"), links)
        self.assertEqual(links["arches", "coaches"], ("v3>coach",))
        self.assertEqual(links["aided", "deputies"], ("v4>deputy",))
        # Neither a shared spelling nor a shared synset transfers a link.
        self.assertEqual({n for _, n in links}, {
            "bod", "bods", "boden", "bodi", "coach", "coaches", "deputy", "deputies",
        })
        self.assertEqual({v for v, _ in links}, {
            "amble", "ambles", "ambled", "ambling", "amblen", "amblo",
            "arch", "arches", "arched", "arching", "aid", "aids", "aided", "aiding",
        })

    def test_verify_before_parse_and_cache_and_isolate_mutations(self):
        raw = _fixture()
        with (
            patch.multiple(roles, environ={"COROLLARY_WORDNET": "test.zip"},
                           SHA256=hashlib.sha256(raw).hexdigest()),
            patch.object(Path, "read_bytes", side_effect=[raw, raw, b"invalid"]),
        ):
            roles.index().clear()
            self.assertIn(("amble", "bod"), roles.index())
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch for test.zip"):
                roles.index()

    def test_installed_archive(self):
        path = Path(roles.environ.get("COROLLARY_WORDNET") or roles._ARCHIVE)
        if not path.exists():
            self.skipTest("pinned Open English WordNet archive unavailable")
        links = roles.index()
        self.assertGreater(len(links), 10_000)
        # Independent archive scan counted 3,168 distinct direct sense links.
        self.assertEqual(len({key for keys in links.values() for key in keys}), 3168)
        self.assertEqual(links["wrote", "writers"], links["write", "writer"])
        for role in ("payer", "payee"):
            self.assertIn(("pay", role), links)


if __name__ == "__main__":
    unittest.main()
