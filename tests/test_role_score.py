"""Check scoring, including deliberately silent readers. No model weights required."""
from importlib.util import find_spec
import json
import re
import unittest
from unittest.mock import patch

from experiments import role_score as score


class IndependentRoles(unittest.TestCase):
    def test_strict_integer_or_explicit_missing(self):
        self.assertEqual(score.strict(" -9\n", False), -9)
        self.assertEqual(score.strict("+0", False), 0)
        self.assertEqual(score.strict("MISSING\n", False), "missing")
        for text in ("", "missing", "MISSING.", "Answer: 6", "12.0", "5 or 7", "٢"):
            self.assertIsNone(score.strict(text, False))
        for text in ("6", "MISSING"):
            self.assertIsNone(score.strict(text, True))

    def test_no_key_until_all_blind_calls_and_silence_gets_no_credit(self):
        seen = []
        read = score._read

        def observe(name, pin):
            if name == "role_keys.json":
                self.assertEqual(len(set(seen)), 80)
            return read(name, pin)

        def infer(q):
            self.assertIs(type(q), str)
            seen.append(q)
            return None, None

        with patch.object(score, "_read", observe):
            r = score.fresh(infer)
        self.assertEqual(len(seen), 80)
        self.assertEqual((r["total"], r["right"], r["wrong"], r["unscored"]), (80, 0, 0, 80))
        self.assertEqual(r["controls"]["unscored"], 8)
        self.assertEqual(r["groups"]["control"]["pairs"], 0)
        self.assertEqual(r["status"], "-"*80)
        self.assertIsNone(r["numeric"]["exact"])
        self.assertIsNone(r["timing"]["ms_per_right"])

    def test_intentional_refusal_is_wrong_on_numeric_cases(self):
        r = score.fresh(lambda q: ("missing", None))
        self.assertEqual((r["right"], r["wrong"], r["unscored"]), (8, 72, 0))
        self.assertEqual((r["wrong_numbers"], r["controls"]["right"]), (0, 8))
        self.assertEqual((r["numbers"], r["pairs"]), (0, 0))

    def test_fixed_direction_never_gets_both(self):
        def subtract(q):
            x, y, *_ = map(int, re.findall("[0-9]+", q))
            return x-y, (1, 0, 1)
        r = score.fresh(subtract)
        self.assertEqual(r["groups"]["direction"]["pairs"], 0)
        self.assertEqual(r["groups"]["direction"]["exact_pairs"], 0)
        self.assertEqual(r["controls"]["wrong_numbers"], 8)
        self.assertEqual(r["numeric"]["proposed"], 72)

    def test_roster_and_oracle_with_preserved_pair_positions(self):
        rows = score._read("role_keys.json", score.KEYS)
        predictions = []
        for i, row in enumerate(rows):
            a, b = row["a"], row["b"]
            if i < 16:
                self.assertEqual(a[:3], [1, b[2], b[1]])
                self.assertEqual(a[3], -b[3])
                self.assertNotEqual(a[3], 0)
            elif i < 24:
                self.assertEqual(a[0], b[0])
                self.assertNotEqual(set(a[1:3]), set(b[1:3]))
            elif i < 32:
                self.assertNotEqual(a[0], b[0])
                self.assertEqual(set(a[1:3]), set(b[1:3]))
            else:
                self.assertIsNone(row["a" if i % 2 == 0 else "b"])
            predictions.extend(("missing", None) if k is None else (k[3], tuple(k[:3]))
                               for k in (a, b))
        self.assertEqual(sum(row["a"][3] > 0 for row in rows[:16]), 8)
        it = iter(predictions)
        oracle = score.fresh(lambda q: next(it))
        self.assertEqual((oracle["right"], oracle["pairs"]), (80, 40))
        for field in ("right", "exact", "ordered", "unordered", "operation"):
            self.assertEqual(oracle["numeric"][field], 72)
        predictions[2] = (None, None)
        it = iter(predictions)
        partial = score.fresh(lambda q: next(it))
        self.assertEqual(partial["groups"]["direction"]["exact_pairs"], 15)
        self.assertEqual(partial["pairs"], 39)
        self.assertEqual(partial["numeric"]["unscored"], 1)

    def test_value_and_program_can_differ_in_correctness(self):
        r = score._check((4, (0, 0, 1)), (2, 2), 4, (2, 0, 1))
        s = score._programs([r])
        self.assertEqual((s["ordered"], s["right"], s["operation"], s["exact"]), (1, 1, 0, 0))
        # Integer executor can decline division. That case still counts.
        declined = score._check((None, (3, 0, 1)), (7, 2), 5, (1, 0, 1))
        self.assertEqual(score._counts([declined])["unscored"], 1)
        for value, program in ((3, (0, 0, 1)), (4, (0, 1, 0)), (4, (2, 0, 2))):
            with self.assertRaises(ValueError):
                score._check((value, program), (2, 2), 4, (2, 0, 1))
        for value in (False, "4", "MISSING", 4.0):
            with self.assertRaises(ValueError):
                score.fresh(lambda q: (value, None))

    @unittest.skipUnless((score.public_chat.DATA/"SVAMP.json").is_file() and find_spec("torch"),
                         "Optional local SVAMP archive and torch")
    def test_public_roster_and_no_public_text_in_report(self):
        seen = []

        def infer(raw):
            seen.append(raw)
            return "missing", None

        r = score.public(infer)
        self.assertEqual((len(seen), r["wrong"], r["wrong_numbers"]), (1000, 1000, 0))
        self.assertEqual((r["bound"]["total"], r["groups"]["total"]), (755, 117))
        self.assertEqual(r["pairs"]["direction"]["total"], 63)
        self.assertIsNone(r["groups"]["exact"])
        self.assertEqual(r["groups_sha256"], "77dc48a7c3d6b985d5a2e10298697af1dfa86ce4ae13364c6ee50c12e826f7a7")
        self.assertEqual(r["labels_sha256"], "ffba09d73e015db316577d586516f37a5d5486e7e97e678cbf14f87eab51dc44")
        self.assertNotIn(seen[0], json.dumps(r))


if __name__ == "__main__":
    unittest.main()
