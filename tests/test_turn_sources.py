"""Synthetic checks for recovering MAWPS turn boundaries. No external files."""
import json
import unittest
from unittest.mock import patch

from experiments import turn_sources as turns
from experiments import turn_distractors as distractors


def problem(body="Lea saw number0 waxwings and number1 starlings.",
            query="How many birds?", equation="+ number0 number1", answer="15", numbers="3.0 12"):
    return dict(Body=body, Ques_Statement=query, Question=body+" "+query,
                Equation=equation, Answer=answer, Numbers=numbers)


def rows(records):
    screened, _ = turns.mawps._unique(records)
    return [(raw, choice) for raw, choice, spans in screened]


class SourceTests(unittest.TestCase):
    def test_same_operation_needs_a_different_legal_answer(self):
        alternatives = distractors.alternatives
        self.assertEqual(list(alternatives((1, 2, 0), (1, 2, 3))), [(0, 1), (1, 2)])
        self.assertEqual(list(alternatives((3, 1, 0), (2, 6, 12))), [(0, 2), (1, 2)])
        self.assertEqual(list(alternatives((3, 1, 0), (2, 6, 5))), [])
        self.assertEqual(list(alternatives((0, 0, 1), (2, 6, 6))), [(1, 2)])
        with self.assertRaises(ValueError):
            list(alternatives((3, 0, 1), (2, 6, 9)))

    def test_changed_pair_differs_from_changed_operation_on_same_pair(self):
        body = "I saw number0 owls, number1 kites and number2 swans."
        records = [problem(body, "Owls and kites?", numbers="3 12 7"),
                   problem(body, "Owls versus kites?", "- number1 number0", "9", "3 12 7"),
                   problem(body, "Swans and kites?", "+ number1 number2", "19", "3 12 7")]
        strict = rows(records)
        self.assertEqual(turns._recover(strict, records)[0], [])
        data, _ = turns._recover(strict, records, arities=(3, 4))
        self.assertEqual(len(data), 3)
        self.assertEqual(distractors.report(data[:2])["changed_pairs"], 0)
        result = distractors.report(data)
        self.assertEqual((result["changed_pairs"], result["hidden_min_errors"]), (1, 1))
        self.assertNotIn("owls", json.dumps(result))

    def test_strict_order_unseen_records_and_masked_duplicates(self):
        original = problem()
        duplicate = problem(numbers="4 2", answer="6")
        other = problem(body="I counted number0 gold and number1 pink stars", query="How many pink per gold?",
                        equation="/ number1 number0", answer="4")
        records = [original, duplicate, problem(query="Irrelevant variant?"), other]
        retained = rows([other, original])
        pin = turns._digest(retained)
        with patch.object(turns, "STRICT", pin), patch.object(turns.mawps, "_read", side_effect=[records[:2], records[2:]]), \
                patch.object(turns.mawps, "dataset", return_value=(retained, {"train_sha256": pin})) as screen:
            data, audit = turns.dataset()
            screen.assert_called_once_with(strict=True)
        self.assertEqual(data, [("I counted 3 gold and 12 pink stars", "How many pink per gold?", (3, 1, 0)),
                                ("Lea saw 3 waxwings and 12 starlings.", "How many birds?", (0, 0, 1))])
        self.assertEqual(audit["operations"], {"add_01": 1, "divide_10": 1})
        self.assertEqual(audit["masked_duplicates"], 1)
        self.assertEqual(audit["punctuation_disagrees"], 1)
        self.assertEqual(audit["train_sha256"], turns._digest(data))
        self.assertNotIn("waxwings", json.dumps(audit))

    def test_two_source_amounts_and_nonempty_request_required(self):
        records = [problem("We need number0 rolls.", "What if we need number1 more?"),
                   problem("We need number0 pins, number1 rings and number2 needles.", "How many pins and rings?",
                           numbers="3 12 7"),
                   problem(query=""), problem()]
        data, audit = turns._recover(rows(records), records)
        self.assertEqual(len(data), 1)
        self.assertEqual(audit["excluded"], {"amount_in_query": 1, "wrong_arity": 1, "empty_request": 1})

    def test_ambiguous_masked_or_surface_split_is_excluded(self):
        body = "I saw number0 hawks and number1 gulls"
        for a, b, surface_only in [
            (problem(body, "Yesterday how many?"), problem(body+" Yesterday", "how many?"), 0),
            (problem(body+".", "How many?"), problem(body+"..", "How many?"), 1),
            (problem(body+".", "How many?"), problem(body+" .", "How many?"), None),
        ]:
            data, counts = turns._recover(rows([a, b]), [a, b])
            if surface_only is None:
                self.assertEqual(len(data), 1)
                self.assertEqual(counts["excluded"], {})
            else:
                self.assertEqual(data, [])
                self.assertEqual(counts["excluded"], {"ambiguous_boundary": 1})
                self.assertEqual(counts["surface_only_conflicts"], surface_only)

    def test_same_source_different_query_is_a_legitimate_contrast(self):
        records = [problem(), problem(query="How many more starlings?", equation="- number1 number0", answer="9")]
        data, audit = turns._recover(rows(records), records)
        self.assertEqual(data[0][0], data[1][0])
        self.assertEqual(audit["unique_prefixes"], 1)
        self.assertEqual(audit["prefix_conflicts"], 1)
        self.assertEqual(audit["conflicting_rows"], 2)
        self.assertEqual(audit["hidden_min_errors"], 1)

    def test_invalid_execution_missing_source_and_changed_pin_fail_closed(self):
        retained = rows([problem()])
        for altered in [[], [problem(answer="7")], [problem(numbers="1 2", answer="3")],
                        [problem(), problem(equation="- number1 number0", answer="9")]]:
            with self.assertRaisesRegex(ValueError, "representative"):
                turns._recover(retained, altered)
        with patch.object(turns.mawps, "dataset", return_value=(retained, {"train_sha256": turns.STRICT})):
            with self.assertRaisesRegex(ValueError, "screen"):
                turns.dataset()
