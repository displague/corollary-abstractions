"""Synthetic training checks for the repeated-label comparison in ADR 0067."""

from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional label training")
class LabelTrainingTests(unittest.TestCase):
    def test_matched_rows_then_seeded_quartets_with_both_swaps(self):
        import train_labels as train
        group = [(f"row{i}",) for i in range(10)]
        vocab = {f"word{i}": i+3 for i in range(197)}
        with patch.object(train, "previous", return_value=([group], vocab)):
            rows, words = train.data(48)
            self.assertEqual((rows, words), train.data(48))
        self.assertEqual(words, vocab)
        self.assertEqual(len(rows), 8+4*48)
        self.assertEqual(rows[:8], list(zip(group[:8], (0, 1, 2, 3, 4, 5, 0, 1), strict=True)))
        orders = set()
        for start in range(8, len(rows), 4):
            quartet = rows[start:start+4]
            self.assertEqual(len({tokens for tokens, _ in quartet}), 4)
            self.assertEqual(len({tuple(sorted(tokens)) for tokens, _ in quartet}), 1)
            self.assertEqual([label for _, label in quartet], [0, 1, 1, 0])
            assignments = set()
            for (tokens, label), (swapped, _) in zip(quartet[:2], quartet[2:], strict=True):
                # Only the two assignment labels move. The measurement still names a.
                i, j = [k for k, word in enumerate(tokens) if word != swapped[k]]
                a, b = tokens[i], tokens[j]
                self.assertEqual((swapped[i], swapped[j]), (b, a))
                self.assertEqual((tokens.count(a), tokens.count(b)), (2, 1))
                assignments.add((a, b))
                capacity = next(k for k, w in enumerate(tokens) if w in ("capacity", "maximum", "limit"))
                count = next(k for k, w in enumerate(tokens) if w in ("count", "contents"))
                self.assertEqual(train.LABELS[label], "capacity" if capacity < count else "contents")
                number, = [k for k, w in enumerate(tokens) if w.isdecimal()]
                measured, = [k for k, w in enumerate(tokens) if w == a and k != i]
                self.assertTrue(max(number, measured) < i or min(number, measured) > j)
                orders.add((a in train.FAMILIAR, number < i))
            self.assertEqual(len(assignments), 1)
        self.assertEqual(orders, {(True, True), (True, False), (False, True), (False, False)})

    def test_vocabulary_drift_or_insufficient_quartets_fail_closed(self):
        import train_labels as train
        with patch.object(train, "previous", return_value=([], {})), self.assertRaisesRegex(
                ValueError, "vocabulary"):
            train.data(1)
        with (patch.object(train, "previous", return_value=([], {str(i): i+3 for i in range(197)})),
              patch.object(train, "contrast", return_value=None),
              self.assertRaisesRegex(ValueError, "Too few")):
            train.data(1)

    def test_audit_counts_collisions_once_and_signs_all_presentations_in_order(self):
        import train_labels as train
        vocab = {"capacity": 3, "count": 4}
        rows = [((a, "means", x, "and", b, "means", y, ".", "miva", "is", "7", "pebs"), label)
                for a, b, first in (("miva", "tovo", 0), ("tovo", "miva", 1))
                for x, y, label in (("capacity", "count", first), ("count", "capacity", 1-first))]*2
        for english in ({}, {"miva": 4, "tovo": 5}):
            for arm in ("baseline", "repeat", "english", "both"):
                with self.subTest(english=english, arm=arm):
                    x, y, digest = train.codes(rows, vocab, arm, english)
                    self.assertEqual((x.shape, x.dtype.str), ((8, LIMIT, 4), "<i2"))
                    self.assertEqual((y.tolist(), y.dtype.str), ([0, 1, 1, 0]*2, "|u1"))
                    self.assertEqual(digest, sha256(x.tobytes()+y.tobytes()).hexdigest())
                    # Exchange only the labels on the same presentations.
                    flipped = [(tokens, 1-label) for tokens, label in rows]
                    self.assertNotEqual(digest, train.codes(flipped, vocab, arm, english)[2])
                    separated = arm in ("repeat", "both") or (arm == "english" and bool(english))
                    expected = dict(counts={"capacity": 4, "contents": 4},
                                    distinct=4 if separated else 2, conflicts=0 if separated else 2)
                    self.assertEqual(train.audit(x, y), expected)

    def test_audit_mode_checks_every_arm_without_training_or_writing(self):
        import train_labels as train
        rows = [(("miva", "is", "7", "pebs"), 1)]
        with (patch.object(sys, "argv", ["train_labels", "--audit"]), patch("builtins.print"),
              patch.object(train, "torch", Mock()), patch.object(train, "data", return_value=(rows, {})),
              patch.object(train, "replay", return_value=({}, None, None)),
              patch.object(train, "codes", wraps=train.codes) as codes,
              patch.object(train, "audit", wraps=train.audit) as audit,
              patch.object(train, "fit") as fit, patch.object(Path, "mkdir") as mkdir,
              patch.object(Path, "open") as opened):
            train.main()
        self.assertEqual([call.args[2] for call in codes.call_args_list], list(train.ARMS))
        self.assertEqual(audit.call_count, len(train.ARMS))
        fit.assert_not_called()
        mkdir.assert_not_called()
        opened.assert_not_called()
