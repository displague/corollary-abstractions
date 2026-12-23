"""Invented CoNLL-U sentences only. No archives or network required."""
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

if find_spec("torch"):
    from experiments.owner_replay import counted_ud as ud


def word(index, form, tag="NOUN", head=0, relation="root"):
    return f"{index}\t{form}\t_\t{tag}\t_\t_\t{head}\t{relation}\t_\t_"


def pair(number="42", noun="pins", tag="NOUN", head=2, relation="nummod"):
    return "\n".join((word(1, number, "NUM", head, relation), word(2, noun, tag)))


@unittest.skipUnless(find_spec("torch"), "requires the project tokenizer")
class CountedUD(unittest.TestCase):
    def test_basic_ids_and_project_offsets(self):
        sentence = "\n".join((
            "# sent_id = invented", word("1-2", "can't", "_", "_", "_"),
            word(1, "ca", "AUX", 3, "aux"), word(2, "n't", "PART", 3, "advmod"),
            word(3, "see", "VERB"), word("3.1", "72", "NUM", "_", "_"),
            word(4, "pins", "NOUN", 3, "obj"), word(5, "or", "CCONJ", 8, "cc"),
            word(6, "8", "NUM", 8, "nummod"), word(7, "red", "ADJ", 8, "amod"),
            word(8, "pins", "NOUN", 4, "conj")))
        rows, counts = ud._parse(sentence)
        self.assertEqual(counts, {"kept": 1})
        self.assertEqual(rows, [(("ca", "n", "'", "t", "see", "pins", "or", "8", "red", "pins"), 10)])

    def test_count_once_including_last_sentence(self):
        before = word(1, "pins") + "\n" + word(2, "8", "NUM", 1, "nummod")
        sentences = [pair(), pair("3.5"), pair("5%"), pair("five"), pair(relation="nmod"),
                     pair(tag="PROPN"), pair(noun="tie-pins"), before]
        rows, counts = ud._parse("\n\n".join(sentences).replace("\n", "\r\n"))
        self.assertEqual(rows, [(("42", "pins"), 2), (("pins", "8"), 1)])
        self.assertEqual(counts, dict(kept=2, multiple_numbers=1, partial_number=1,
                                      no_number=1, not_nummod=1, not_noun=2))

    def test_competing_and_partial_numbers(self):
        for form in ("1,000", "-3", ".5", "4th", "5/6", "8%", "item7"):
            with self.subTest(form=form):
                self.assertEqual(ud._parse(pair(form))[0], [])
        for other in ("4", "a2", "3rd"):
            self.assertEqual(ud._parse(pair() + "\n" + word(3, other))[0], [])
        for sign in ("%", "−"):
            forms = [sign, "5"] if sign == "−" else ["5", sign]
            sentence = "\n".join([word(i, w, "NUM", 3, "nummod") for i, w in enumerate(forms, 1)]
                                 + [word(3, "pins")])
            self.assertEqual(ud._parse(sentence)[1], dict(kept=0, partial_number=1))

    def test_alignment_and_width(self):
        for invalid in (pair(head=0), pair(head=3), pair(head="_"), pair() + "\ntruncated",
                        pair() + "\n" + word(2, "pins"), pair() + "\n" + word(4, "pins"),
                        pair() + "\n" + word(3, "lost_part")):
            self.assertEqual(ud._parse(invalid)[0], [])
        full = pair() + "".join("\n" + word(i, "go", "VERB", 2, "acl") for i in range(3, 32))
        self.assertEqual(ud._parse(full)[1], {"kept": 1})
        self.assertEqual(ud._parse(full + "\n" + word(32, "."))[1], dict(kept=0, length=1))

    def test_source_pins_and_isolated_split(self):
        manifest = Path(__file__).resolve().parents[1] / "data_sources" / "manifest.json"
        pins = {s["id"]: (s["filename"], s["sha256"])
                for s in json.loads(manifest.read_bytes())["sources"] if s["group"] == "ewt"}
        self.assertEqual(set(ud.PINS), {"train", "dev"})
        self.assertEqual(pins, {f"ewt-{k}": (f"ewt/en_ewt-ud-{k}.conllu", v)
                                for k, v in ud.PINS.items()})
        with self.assertRaises(ValueError):
            ud.load("test")
        with TemporaryDirectory() as tmp, patch.object(ud, "ARCHIVE", Path(tmp)):
            file = Path(tmp) / "en_ewt-ud-train.conllu"
            data = pair().encode()
            file.write_bytes(data)
            with patch.dict(ud.PINS, train=sha256(data).hexdigest()):
                self.assertEqual(ud.load("train"), ([(("42", "pins"), 2)], {"kept": 1}))
                file.write_bytes(b"\xff")
                with self.assertRaisesRegex(ValueError, "Changed EWT"):
                    ud.load("train")
