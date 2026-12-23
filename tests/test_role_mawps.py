"""Synthetic supervision and contamination controls. No archived text required."""

from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments import role_mawps as data
from experiments.quantity_literals import NUM


def example(**overrides):
    body = "Cali found number0 ribbons and number1 pins."
    question = "How many items did Cali find?"
    row = dict(Question=body+" "+question, Body=body, Ques_Statement=question,
               Numbers="6.0 11.00", Equation="+ number1 number0", Answer="17.0")
    row.update(overrides)
    return row


class RoleMawps(unittest.TestCase):
    def test_literal_order_and_exact_execution(self):
        raw, choice, spans = data.annotate(example())
        self.assertEqual(choice, (0, 0, 1))
        self.assertIn("6 ribbons and 11 pins", raw)
        self.assertEqual(spans[0].count(NUM), 2)
        self.assertEqual(data.annotate(example(Equation="- number1 number0", Answer="5"))[1],
                         (1, 1, 0))
        self.assertEqual(data.annotate(example(Equation="* number1 number0", Answer="66"))[1],
                         (2, 0, 1))
        self.assertEqual(data.annotate(example(Equation="/ number1 number0",
                                              Numbers="3 9.0", Answer="3"))[1], (3, 1, 0))

    def test_reject_ambiguous_or_fabricated_values(self):
        for changes in ({"Numbers": "-6 11"}, {"Numbers": "6.00000001 11"},
                        {"Numbers": "6e0 11"}, {"Numbers": "6"}, {"Numbers": "6 11 3"},
                        {"Equation": "+ number0 number0"}, {"Equation": "+ number0 number2"},
                        {"Equation": "+ 6 number1"}, {"Equation": "/ number1 number0", "Answer": "2"},
                        {"Equation": "- number0 number1", "Answer": "-5"}, {"Answer": "17.0001"},
                        {"Answer": "18"}, {"Question": "number0 and number0 together?"},
                        {"Question": "number1 and number0 together?"},
                        {"Question": "number0 and number1 and 5 together?"},
                        {"Question": "number0 dozen and number1 together?"}):
            with self.subTest(changes=changes), self.assertRaises(data.Rejected):
                data.annotate(example(**changes))

    def test_duplicate_and_conflict_accounting(self):
        twin = example(Numbers="1 3", Answer="4")
        kept, audit = data._unique([example(), twin])
        self.assertEqual(len(kept), 1)
        self.assertEqual(audit["duplicates"], 1)
        conflict = example(Equation="- number1 number0", Answer="5")
        kept, audit = data._unique([example(), conflict, example(Answer="9")])
        self.assertEqual(kept, [])
        self.assertEqual(audit["conflicts"], 2)
        self.assertEqual(audit["rejected"], {"arithmetic": 1})

    def test_body_with_no_number_and_no_answer_fields(self):
        body = "At the market."
        q = "Suppose there are number0 pears. How many more than number1?"
        projections = data._spans(dict(Question=body+" "+q, Body=body, Ques_Statement=q))
        self.assertEqual(projections[-1], ("at", "the", "market"))
        self.assertEqual(len(projections), 3)
        with self.assertRaisesRegex(ValueError, "source boundary"):
            data._spans(example(Body="Some other body."))

    def test_inclusive_thresholds_and_short_exact_matches(self):
        # Six distinct trigrams on each side. Four shared trigrams give
        # 4/8 and three give 3/9. The short case is exact-only.
        training = [(tuple(x),) for x in ("abcdefgh", "abcdefff", "pqrst", "wxyz")]
        held = [(tuple(x),) for x in ("abcdefXY", "pqrsv", "wxyz")]
        self.assertEqual(data._hits(training, held, 2), ({3}, {0, 1}))
        held[0] = (tuple("abcdeXYZ"),)
        self.assertEqual(data._hits(training, held, 2), ({3}, set()))
        self.assertEqual(data._hits(training, held, 3), ({3}, {0, 1}))

    def test_unit_change_and_transitive_family_removal(self):
        first = ("a", NUM, "buttons")
        other = ("a", NUM, "beads")
        rows = [("first", (1, 1, 0), (first, ("shared",))),
                ("second", (1, 0, 1), (("different",), ("shared",), ("joint",))),
                ("third", (0, 0, 1), (("third",), ("joint",))),
                ("safe", (0, 0, 1), (("independent",),))]
        kept, audit = data._screen(rows, {"audit": [(other,)]}, True)
        self.assertEqual(kept, [("safe", (0, 0, 1))])
        self.assertEqual(audit["extra_unit"], 1)
        self.assertEqual(audit["siblings"], 2)
        self.assertEqual(audit["train_sha256"], sha256(json.dumps(kept).encode()).hexdigest())
        self.assertNotIn("shared", json.dumps(audit))
        self.assertNotEqual(data._unit((NUM, "buttons")), data._unit((NUM, "pens")))

    def test_digest_guard_precedes_csv_parsing(self):
        with patch.object(Path, "read_bytes", return_value=b"damaged"):
            with self.assertRaisesRegex(ValueError, "Changed role source"):
                data._read("cv_mawps/train.csv")
        with self.assertRaises(ValueError):
            data.dataset(strict=1)


if __name__ == "__main__":
    unittest.main()
