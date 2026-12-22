"""ADR 0071 synthetic training checks. No checkpoints or evaluation conversations."""

from collections import Counter
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import NoteReading, Reading, ReportReading, _addressed
from qualifier_examples import KINDS, PEOPLE, UNITS, examples


class QualifierExamplesTests(unittest.TestCase):
    def test_reproducible_groups_have_the_expected_budget_and_order(self):
        self.assertEqual(KINDS, ("skip", "direct", "deny", "uncertain", "assume", "report", "contents"))
        rows = list(examples(12))
        self.assertEqual(rows, list(examples(12)))
        self.assertEqual(len(rows), 12*12)
        self.assertEqual(len({t for t, _, _ in rows}), len(rows))
        for start in range(0, len(rows), 12):
            kinds = [KINDS[k] for _, k, _ in rows[start:start+12]]
            self.assertEqual(kinds, ["direct", "deny", "direct", "uncertain", "direct", "assume",
                                     "direct", "report", "contents", "contents", "skip", "skip"])

    def test_same_words_different_scope_in_both_sentence_orders(self):
        rows = list(examples(32))
        orders = Counter()
        for start in range(0, len(rows), 12):
            for offset in (0, 2, 4, 6):
                (a, _, x), (b, k, y) = rows[start+offset:start+offset+2]
                self.assertCountEqual(a.tokens, b.tokens)
                self.assertNotEqual(a.tokens, b.tokens)
                self.assertEqual([a.tokens[i] for i in x[:4]], [b.tokens[i] for i in y[:4]])
                first = x[2] < a.tokens.index(".")
                self.assertEqual(y[2] < b.tokens.index("."), first)
                orders[KINDS[k], first] += 1
                # The extra words leave the background and enter the measurement.
                def measured(t):
                    end = t.tokens.index(".")
                    return Counter(t.tokens[:end] if first else t.tokens[end+1:-1])

                self.assertLess(measured(a), measured(b))
                if KINDS[k] == "report":
                    self.assertEqual(x[4], -1)
                    person = b.tokens[y[4]]
                    self.assertNotEqual(person, b.tokens[y[3]])
                    self.assertNotEqual(a.tokens.index(person) < a.tokens.index("."), first)
        self.assertEqual(orders, {(kind, first): 16 for kind in KINDS[2:6] for first in (True, False)})

    def test_roles_pass_existing_address_validation_and_only_measurement_reports_have_speakers(self):
        people = {w.casefold() for w in PEOPLE}
        report_orders = set()
        for turn, code, at in examples(36):
            kind = KINDS[code]
            self.assertEqual(turn.tokens.count("."), 2)
            self.assertEqual(len(turn.quantities), 1)
            if kind == "skip":
                self.assertEqual(at, (-1,)*5)
                continue
            if kind == "report":
                p = ReportReading("assert", "individual", "attributed", *at,
                                  tentative=False, possible=False)
                report_orders.add(at[4] < at[3])
                self.assertIn(turn.tokens[at[4]], people)
            else:
                cls = NoteReading if kind in ("assume", "contents") else Reading
                p = cls("assert" if kind == "direct" else kind, "individual", "direct", *at)
                self.assertEqual(at[4], -1)
            self.assertIsNotNone(_addressed(turn, p, ""))
            self.assertIn(turn.tokens[at[3]], people)
            self.assertIn(turn.tokens[at[1]], UNITS)
            boundary = turn.tokens.index(".")
            self.assertEqual({i < boundary for i in at if i >= 0}, {at[2] < boundary})
        self.assertEqual(report_orders, {True, False})
