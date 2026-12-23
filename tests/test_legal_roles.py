"""Adversarial quantity choices, native retries and sealed public controls."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class LegalRolesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(ROOT), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import legal_reader
        import legal_native
        import legal_score
        cls.study = legal_reader
        cls.native = legal_native
        cls.score = legal_score
        cls.txt = legal_reader.reader.parse("20 lengths of 3 knots per 2 lengths")

    def scores(self, action=(9, 0, 0), factor=(4, 5, 3), divisor=(-1, 2, 0, 1.5), unit=(0, 3, 1)):
        return [self.study.torch.tensor(values, dtype=self.study.torch.float32)
                for values in (action, factor, divisor, unit, [0], [0])]

    def test_legal_repair_does_not_require_changing_the_division_operation(self):
        s = self.scores()
        self.assertTrue(self.study.conflict(s, self.txt))
        self.assertEqual(self.study.reader.Reader.decide(s, self.txt, None), (("pass",), -1))
        self.assertEqual(self.study.decide(s, self.txt, True), (("new", 0, 1, 2), 1))

    def test_do_not_fabricate_multiplication(self):
        s = self.scores(divisor=(1.9, 2, 0, 1.5))
        self.assertEqual(self.study.decide(s, self.txt), (("new", 0, 1, -1), 1))
        self.assertEqual(self.study.decide(s, self.txt, True), (("pass",), -1))

    def test_ties_zero_and_nonopening_are_never_repaired(self):
        for scores in (self.scores(factor=(4, 5, 3.5)), self.scores(unit=(4, 4, 3)),
                       self.scores(action=(9, 9, 0)), self.scores(action=(1, 2, 0))):
            self.assertEqual(self.study.decide(scores, self.txt, True), (("pass",), -1))
        zero = self.txt.update(0, 0)
        self.assertFalse(self.study.conflict(self.scores(), zero))
        self.assertEqual(self.study.decide(self.scores(), zero, True), (("pass",), -1))

    def test_incompatible_integer_result_rejected(self):
        unpack = self.native.unpack
        self.assertIsNone(unpack(-1, self.txt.values))
        self.assertEqual(unpack(0, self.txt.values), (("pass",), -1))
        for bad in (-2, 1, 2211, 1011, 4011):
            with self.assertRaises(ValueError):
                unpack(bad, self.txt.values)
        self.assertEqual(unpack(1211, self.txt.values), (("new", 0, 1, 2), 1))
        self.assertEqual(unpack(211, self.txt.values), (("new", 0, 1, 2), 0))

    def test_fixed_divisor_is_limited_on_every_position(self):
        keys = self.score.labels(self.score.reference.schedule(ROOT))
        kept = [k for k in keys if k["kind"] == "rate"]
        for d in (1, 2, 3):
            guesses = [self.score.fixed(self.study.reader.parse(line).values, d)
                       for line, key in zip(self.score.reference.schedule(ROOT), keys)
                       if key["kind"] == "rate"]
            result = self.score.summarize(guesses, kept)
            self.assertEqual([result["correct"], result["wrong"]], [8, 16])

    def test_preexisting_question_always_delegates(self):
        with patch.object(self.study.native.Native, "__init__", return_value=None):
            original = self.study.native.Native([])
        original.models = [None]*3
        panel = self.study.Panel(original, self.study.Counter(), preserve=True)
        with patch.object(original, "consensus", return_value="unchanged") as run:
            self.assertEqual(panel.consensus(self.txt, self.txt), "unchanged")
            run.assert_called_once_with(self.txt, self.txt)
            self.assertEqual(panel.consensus(self.study.reader.parse("9 and 11"), None), "unchanged")
            self.assertEqual(run.call_count, 2)

    def test_lexical_masks_keep_addresses_and_external_equality(self):
        import legal_style as study
        text = self.study.reader.parse("3 red beads on 6 cords. Will 9 cords need more red beads?")
        vocab = {word: i for i, word in enumerate(sorted(set(text.words)), 2)}
        normal = study.q.features(text, None, vocab)
        for arm in ("adjacent", "structure"):
            v = study.masked(text, vocab, arm)
            self.assertEqual(v[study.q.NUM], vocab[study.q.NUM])
            changed = study.q.features(text, None, v)
            self.assertEqual(changed[1:], normal[1:])
            for word, index in zip(text.words, changed[0]):
                if word in {"red", "cords"}:
                    self.assertEqual(index, 1)
                if word == "beads":
                    self.assertEqual(index, vocab[word] if arm == "adjacent" else 1)
        with self.assertRaises(ValueError):
            study.masked(text, vocab, "label")

    def test_unique_after_masking_rejects_seen_and_duplicate_encodings(self):
        import legal_style as study
        text = self.txt
        class Model:
            vocab = {study.q.NUM: 2}
            def __call__(self, ids, *_):
                n = len(ids)
                return [study.torch.tensor([0., 0., 1.]).repeat(n, 1)] + [
                    study.torch.zeros(n, 10) for _ in range(5)]
        rows = [(text, ("new", 0, 1, 2), None)]*2
        panel = [Model() for _ in range(3)]
        result = study.analyze(rows, panel, "structure", set())
        self.assertEqual(result["total"]["original_pass"], 2)
        self.assertEqual(result["unseen"]["original_pass"], 1)
        known = {study.encoded(text, panel[0].vocab)}
        again = study.analyze(rows, panel, "structure", known)
        self.assertEqual(again["echoes"], 2)
        self.assertEqual(again["unseen"]["rows"], 0)

    def test_native_matches_random_conflicts_or_retries(self):
        q = self.study.native
        if not q.BINARY.is_file() or not q.stamp().is_file() or q.stamp().read_bytes() != q.receipt():
            self.skipTest("A qualified local native build is required")
        try:
            rank = self.native.Rank(q.BINARY)
        except AttributeError:
            self.skipTest("Rebuild the optional ratio scorer and requalify")
        torch = self.study.torch
        rng = torch.Generator().manual_seed(4031)
        checked = 0
        for n in range(3, 11):
            text = self.study.reader.Text(("<num>",)*n, tuple(range(n)))
            for _ in range(64):
                row = torch.randn(54, generator=rng)
                row[:3] = torch.tensor([10., 0., 0.])
                for start in (3, 14, 24):
                    row[start+n:start+10] = -1e4
                parts = row.split(self.study.native.LENGTHS)
                if self.study.conflict(parts, text):
                    answer = rank(row.tolist(), text.values)
                    if answer is not None:
                        self.assertEqual(answer, self.study.decide(parts, text, True))
                        checked += 1
        self.assertGreater(checked, 40)
