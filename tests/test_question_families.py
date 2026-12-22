"""Synthetic fixtures only. No public rows, checkpoints, model calls or network."""
from fractions import Fraction
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


@unittest.skipUnless(find_spec("torch"), "requires Torch for the actual reader encoding")
class QuestionFamiliesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]/"experiments"), *sys.path]):
            import question_families
        cls.q = question_families

    def row(self, body, request, target, answer=0):
        return self.q.Row(self.q.reader.prepare(body+" "+request), self.q.parse(body).words,
                          Fraction(answer), target)

    def test_signed_direction_and_canonical_addresses(self):
        text = self.q.parse("I have 4, 12 and 3.")
        for op, answer, choice in (("+", 16, (0, 0, 1)), ("*", 48, (2, 0, 1)),
                                   ("-", 8, (1, 1, 0)), ("/", 3, (3, 1, 0))):
            self.assertEqual(self.q.target(text, f"( 12.0 {op} 4.0 )", answer), (choice, "bound"))
        self.assertEqual(self.q.target(text, "( 4 - 12 )", -8), ((1, 0, 1), "bound"))
        for equation, answer in (("( 4 / 12 )", Fraction(1, 3)), ("( 12 - 4 )", 5)):
            with self.assertRaises(ValueError):
                self.q.target(text, equation, answer)

    def test_no_invented_addresses_or_partial_equations(self):
        text = self.q.parse("4 3 3 8")
        for equation in ("( 4 + 3 )", "( 4 + 4 )", "( 4 + 9 )", "( 4 + 8.5 )"):
            self.assertEqual(self.q.target(text, equation, 0), (None, "unbound"))
        for equation in ("( ( 4 + 8 ) / 3 )", "( 4 + 8 ) trailing"):
            self.assertEqual(self.q.target(text, equation, 0), (None, "other_equation"))

    def test_groups_keep_all_contrasts_and_distinguish_signature_from_answer(self):
        rows = [
            self.row("I have 3 and 5.", "How many combined?", (0, 0, 1), 8),
            self.row("I have 4 and 12.", "How many extra?", (1, 1, 0), 8),
            self.row("I have 1 and 6.", "How many overall?", (0, 0, 1), 7),
            self.row("I have 7 and 4.", "How many tomorrow?", None),
            self.row("I have 9 and 7.", "What about the two?", (1, 0, 1)),
            self.row("I have 2 and 8", "How many extra?", (1, 1, 0)),
            self.row("I have 3 and 5.", "How many plus 7?", None),
            self.row("I have 3 and 5.", "Add 7 more now?", None),
        ]
        report, matched, groups = self.q.public_audit(rows, {})
        self.assertEqual((matched, groups), ([[0, 1, 2, 3]], [[0, 1, 2]]))
        self.assertEqual((report["total"], report["boundary_early"]), (8, 1))
        self.assertEqual(report["pairs"], {"operation": 2, "same": 1})
        self.assertNotEqual(report["groups_sha256"], self.q.digest([[0, 1]]))
        rows[1] = self.row("I have 4 and 12.", "How many extra?", (1, 0, 1), -8)
        changed, _, _ = self.q.public_audit(rows, {})
        self.assertEqual(changed["groups_sha256"], report["groups_sha256"])
        self.assertNotEqual(changed["labels_sha256"], report["labels_sha256"])
        self.assertEqual(self.q.contrasts(rows, [[0, 2, 3]]), [])

    def test_program_differences(self):
        for expected, b in (("direction", (1, 1, 0)), ("pair", (1, 0, 2)),
                            ("operation", (3, 0, 1)), ("operation_and_pair", (0, 1, 2))):
            self.assertEqual(self.q.change((1, 0, 1), b), expected)

    def test_anonymous_repeat_pattern_and_blind_tensor_checks(self):
        rows = [self.row("Ari has 4 pins. Bea has 8 pins.", "Ari or Bea?", (1, 0, 1)),
                self.row("Ari has 5 pins. Bea has 9 pins.", "Bea or Ari?", (1, 1, 0))]
        groups = [[0, 1]]
        self.assertNotEqual(*map(self.q.anonymous, rows))
        self.assertEqual(self.q.anonymous(rows[0]), self.q.anonymous(
            self.row("Ren has 7 pins. Kai has 2 pins.", "Ren or Kai?", None)))
        vocab = {"<num>": 2, "ari": 3, "bea": 4}
        for arm in ("context", "shape"):
            conflicts = self.q.check_encodings(rows, groups, groups, arm, vocab)
            self.assertEqual(conflicts, {(0, 1): [(0, 1)]})
        self.assertFalse(self.q.check_encodings(rows, groups, groups, "words", vocab))
        self.assertTrue(self.q.check_encodings(rows, groups, groups, "words", {"<num>": 2}))

        # One changed link is enough to invalidate even an unlabelled group.
        tensors = self.q.reader.encode([r.sample for r in rows], vocab, "context")
        tensors[-1][1, 0, 0] += 1
        with patch.object(self.q.reader, "encode", return_value=tensors):
            with self.assertRaisesRegex(ValueError, "leaks"):
                self.q.check_encodings(rows, groups, [], "context", vocab)

    def test_near_match_uses_distinct_trigrams_and_inclusive_threshold(self):
        words = tuple("abcdefgh")
        result, flagged = self.q.similarities([words, words[:7]], [tuple("abcdefxy"), words[:7]])
        self.assertEqual(result["maximum"], .5)
        self.assertEqual((result["train"], result["other"], result["links"], flagged), (1, 1, 1, {0}))
        repeated, _ = self.q.similarities([tuple("aaaaaaaa")], [tuple("aaaaaaaaaa")])
        self.assertEqual(repeated["maximum"], 1)


if __name__ == "__main__":
    unittest.main()
