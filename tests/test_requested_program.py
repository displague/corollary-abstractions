"""No archived data or trained checkpoint needed for these controls."""
from importlib.util import find_spec
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class RequestedProgramTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(HERE), *sys.path]):
            import requested_program
        cls.r = requested_program
        cls.sum = cls.r.prepare("I have 8 red and 4 blue. What is the total?")
        cls.diff = cls.r.prepare("I have 8 red and 4 blue. What is the difference?")
        cls.vocab = {"<num>": 2, "difference": 3, "total": 4, "blue": 5}

    def test_quantity_invariance_and_request_control(self):
        r = self.r
        changed = r.prepare("I have 83 red and 41 blue. What is the total?")
        for mode in r.ARMS:
            features = r.encode_one(self.sum, self.vocab, mode)
            self.assertEqual(features, r.encode_one(changed, self.vocab, mode))
            self.assertEqual(features == r.encode_one(self.diff, self.vocab, mode),
                             mode in ("context", "shape"))
        self.assertIsNone(r.prepare("How many now?"))
        self.assertIsNone(r.prepare("I have 4. How many now?"))
        self.assertIsNone(r.prepare("9 and 11. ?"))
        self.assertIsNone(r.prepare("9 and 11. ..."))

    def test_legal_and_stable_with_padding(self):
        r = self.r
        reader = r.Reader(self.vocab, "words", 11).eval()
        sample = r.prepare("The shop has 5 pads at 7 each. I saw 12 signs. How much?")
        short = reader.predict(self.sum)
        self.assertEqual(next(reader.predict_many([self.sum, sample])), short)
        scores = reader(*r.encode([self.sum, sample], self.vocab, "words"))
        self.assertEqual(scores.isfinite().sum((1, 2, 3)).tolist(), [6, 18])
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/"test.pt"
            r.save(reader, path)
            self.assertEqual(r.load(path, "words", 11).predict(self.sum), short)
            with self.assertRaises(ValueError):
                r.load(path, "shape", 11)
            with self.assertRaises(FileExistsError):
                r.save(reader, path)
