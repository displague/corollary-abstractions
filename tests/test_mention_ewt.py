"""Invented CoNLL-U rows only. The tests need no EWT files or fitted models."""
from contextlib import contextmanager
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from experiments import mention_ewt as ewt


def word(index, form, upos="NOUN", lemma="_", features="_"):
    return f"{index}\t{form}\t{lemma}\t{upos}\t_\t{features}\t0\troot\t_\t_"


@contextmanager
def pinned(**splits):
    files, pins = {}, {}
    for split, text in splits.items():
        data = text.encode()
        files[ewt.ARCHIVE / f"en_ewt-ud-{split}.conllu"] = data
        pins[split] = sha256(data).hexdigest()
    with patch.dict(ewt.PINS, pins), patch.object(
            Path, "read_bytes", autospec=True, side_effect=files.__getitem__):
        yield files


class MentionEWT(unittest.TestCase):
    def test_case_positions_participle_and_auxiliary(self):
        text = "\n".join((
            "# sent_id = invented", word("1-2", "Ziv's", "_"), word(1, "Ziv", "PROPN"),
            word(2, "'s", "PART"), word(3, "X9-pins"), word(4, "were", "AUX", "be"),
            word("4.1", "skip", "VERB"), word(5, "sold", "VERB", "sell", "VerbForm=Part"),
            word(6, "!", "PUNCT")))
        with pinned(train=text):
            self.assertEqual(list(ewt.examples("train")), [
                (("Ziv", "'", "s", "X", "9", "-", "pins", "were", "sold", "!"),
                 (1, 0, 0, 0, 0, 0, 0, 0, 2, 0))])

    def test_reject_whole_sentences_and_limit_after_splitting(self):
        invalid = [word(1, "a-b", "PROPN"), word(1, "re-paint", "VERB"),
                   word(1, "8", "VERB"), word(1, "caf\u00e9"), word(1, "." * 97),
                   word(1, "   "), word(1, "keep") + "\nmalformed", word(2, "gap")]
        full = word(1, "." * 95) + "\n" + word(2, "Ve", "PROPN")
        text = "\n\n".join([full, *invalid, word(1, "blue")]).replace("\n", "\r\n")
        with pinned(dev=text):
            self.assertEqual(list(ewt.examples("dev")), [
                ((".",) * 95 + ("Ve",), (0,) * 95 + (1,)), (("blue",), (0,))])

    def test_verb_lookup_uses_all_train_words_and_preserves_ambiguity(self):
        rows = [word(1, "SAW", "VERB", "See"), word(1, "saw", "VERB", "saw"),
                word(1, "Saw", "VERB", "see"), word(1, "was", "AUX", "be"),
                word(1, "saws", "NOUN", "saw"), word(1, "re-use", "VERB", "reuse"),
                word(1, "went", "VERB", "go!"), word(1, "are", "VERB"),
                word(1, "caf\u00e9") + "\n" + word(2, "Flew", "VERB", "fly")]
        with pinned(train="\n\n".join(rows), dev=word(1, "saw", "VERB", "invent")):
            forms = ewt.verb_forms()
            self.assertEqual(forms, {"saw": {"see", "saw"}, "see": {"see"},
                                     "flew": {"fly"}, "fly": {"fly"}})
            self.assertTrue(all(isinstance(v, frozenset) for v in forms.values()))

    def test_whole_split_checked_before_first_yield(self):
        with self.assertRaises(ValueError):
            next(ewt.examples("test"))
        with pinned(train=word(1, "go", "VERB", "go") + "\n\n") as files:
            files[ewt.ARCHIVE / "en_ewt-ud-train.conllu"] += b"\xff"
            with self.assertRaisesRegex(ValueError, "Changed EWT train"):
                next(ewt.examples("train"))
            with self.assertRaisesRegex(ValueError, "Changed EWT train"):
                ewt.verb_forms()

    @unittest.skipUnless(find_spec("torch"), "reference readers import Torch")
    def test_reference_pins_and_inventory_alignment(self):
        root = Path(ewt.__file__).parent
        with patch.object(sys, "path", [str(root), *sys.path]):
            import inventory_reader
            from experiments.owner_replay import counted_ud
        self.assertEqual(ewt.PINS, counted_ud.PINS)
        self.assertEqual(ewt.ARCHIVE, counted_ud.ARCHIVE)
        forms = ["Ziv", "'s", "box_2", "is", "21.7%", "re-stocked", "?!"]
        with pinned(dev="\n".join(word(i, form) for i, form in enumerate(forms, 1))):
            tokens, _ = next(ewt.examples("dev"))
            self.assertEqual(tuple(t.lower() for t in tokens), inventory_reader.tokens(" ".join(forms)))
