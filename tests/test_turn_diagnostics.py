"""Synthetic checks of operation and source diagnostics, without trained readers."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

from experiments.operation_program import Python


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class TurnDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import turn_evidence
            import turn_mask
            import turn_reader
            import turn_width
        cls.width = turn_width
        cls.reader = turn_reader
        cls.mask = turn_mask
        cls.evidence = turn_evidence
        cls.program = turn_reader.fit.base.Program

    def test_width_keeps_original_distances_and_body_only_values(self):
        counts = [" ".join(map(str, range(1, n+1))) for n in range(1, 12)]
        query = "How many if I add 11?"
        history = counts + ["1 dozen and 3", "Only 8", "no amounts"]
        chosen = list(self.width.candidates(history, query, 10))
        self.assertEqual(len(chosen), 9)
        for n, row in zip(range(10, 1, -1), chosen, strict=True):
            distance, message, words, values = row
            self.assertEqual((distance, message), (len(history)-n+1, counts[n-1]))
            self.assertEqual(words, tuple(counts[n-1].split()))
            self.assertEqual(values, tuple(range(1, n+1)))
        self.assertEqual(list(self.width.candidates(history, query, 2)), chosen[-1:])
        self.assertEqual(list(self.width.candidates(history, "", 10)), [])
        self.assertEqual(list(self.width.candidates(["2 7 "+"x "*92], "add them all", 10)), [])

    def test_turn_boundary_keeps_the_whole_request_and_original_addresses(self):
        source = "9 bolts and 3 nuts and 4 wires"
        question = "I mean the nuts. What was their share?"
        plan = self.program.decode((1, 2, 1))
        panel = Mock()
        panel._decide.return_value = (1, plan)
        seen = []
        for split, boundary in (("turn", 8), ("inferred", 12)):
            self.assertEqual(self.width.program(panel, source, question, split), plan)
            text, start = panel._decide.call_args.args[0]
            self.assertEqual(start, boundary)
            self.assertEqual(text.values, (9, 3, 4))
            seen.append(text)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(self.width.program(panel, source, "Any left", "inferred"), plan)
        self.assertEqual(panel._decide.call_args.args[0][1], 0)
        self.assertIsNone(self.width.program(panel, source, "?", "turn"))
        self.assertEqual(panel._decide.call_count, 3)
        panel._decide.return_value = (None, None)
        self.assertIsNone(self.width.program(panel, source, question, "turn"))

    def test_echo_cannot_replace_a_source_even_if_the_value_is_identical(self):
        source = "10 coins and 6 buttons"
        panel = Mock()
        for choice in ((1, 0, 2), (1, 2, 1)):
            panel._decide.return_value = (4, self.program.decode(choice))
            self.assertIsNone(self.width.program(panel, source, "What about 10?", "turn"))
        panel._decide.return_value = (4, self.program.decode((1, 0, 1)))
        self.assertIsNotNone(self.width.program(panel, source, "What about 10?", "turn"))
        panel._decide.assert_called()
        ten = "1 2 3 4 5 6 7 8 9 10"
        panel._decide.reset_mock()
        panel._decide.return_value = (9, self.program.decode((1, 9, 0)))
        self.assertEqual(self.width.program(panel, ten, "Difference?", "turn").left, 9)
        self.assertIsNone(self.width.program(panel, ten, "Difference from 1?", "turn"))
        panel._decide.assert_called_once()
        control = self.width.program(panel, ten, "Difference from 1?", "add")
        self.assertEqual(control, self.program.decode((0, 0, 1)))
        panel._decide.assert_called_once()

    def test_correct_number_does_not_establish_the_program(self):
        # 4 minus 2 and 4 divided by 2 both give 2.
        source = "4 blue and 2 red"
        trace = dict(distance=1, source=source, prior=True, kind="program", total=2,
                     op="divide", slots=[0, 1])
        step = dict(distance=1, stage="program", allowed=True)
        row = dict(traces=[None, trace], decisions=[None, step], replies=["", "2"])
        classify = self.evidence.classify
        self.assertEqual(classify(row, "c", (3, 0, 1), source), "exact")
        self.assertEqual(classify(row, "c", (1, 0, 1), source), "operation")
        self.assertEqual(classify(row, "w", (3, 1, 0), source), "direction")
        self.assertEqual(classify(row, "c", None, source), "uncertified")
        with self.assertRaises(ValueError):
            classify(row, "w", (3, 0, 1), source)
        with self.assertRaises(ValueError):
            classify(row, "c", (3, 0, 1), "Different source")

        def attribution(candidate, target=(3, 0, 1), answer=2):
            return self.width.attribution([candidate], {"outcomes": "c"}, {"outcomes": "u"},
                                          [Mock(target=target, answer=answer)], [[source, "Share?"]])
        self.assertEqual(attribution(row)["gained_exact"], 1)
        self.assertEqual(attribution(row, (1, 0, 1))["gained_exact"], 0)
        with self.assertRaises(ValueError):
            attribution(row, answer=7)
        for bad in (dict(row, decisions=[None, None]), dict(row, replies=["", "3"]),
                    dict(row, decisions=[None, dict(step, allowed=False)]),
                    dict(row, decisions=[None, dict(step, distance=2)]),
                    dict(row, traces=[None, dict(trace, prior=False)]),
                    dict(row, traces=[None, dict(trace, total=9)]),
                    dict(row, traces=[None, dict(trace, source="Elsewhere")])):
            with self.assertRaises(ValueError):
                classify(bad, "c", (3, 0, 1), source)
            with self.assertRaises(ValueError):
                attribution(bad)

    def test_no_number_can_follow_refusal_missing_or_invalid_execution(self):
        for event, stage in ((None, "no attempt"), ({"stage": "rejected"}, "rejected"),
                             ({"stage": "no program", "present": False}, "missing"),
                             ({"stage": "no program", "present": True}, "no program"),
                             ({"stage": "program"}, "invalid")):
            row = dict(traces=[None, None], decisions=[None, event])
            self.assertEqual(self.evidence.classify(row, "u", None, "source"), stage)
            self.assertEqual(self.evidence.classify(row, "c", None, "source"), "other answer")

    def test_mean_probabilities_differ_from_majority_of_hard_votes(self):
        weak = [0, .01, .01, 0, 0, 0, 0, 0]
        strong = [10, 0, 0, 0, 0, 0, 0, 10]
        rows = [weak, strong, weak]
        decide = self.reader.decision
        self.assertEqual(decide(rows), (False, 5))
        self.assertEqual([decide(rows, i) for i in range(3)], [(True, 0), (False, 5), (True, 0)])
        self.assertEqual(decide([[0, 0, 1, 0, 0, 0, 0, 0]]*3), (False, 0))
        self.assertEqual(decide([[0, 1, 1, 1, 0, 0, 0, 0]]*3), (True, None))
        for bad in (True, -1, 3, 1.5):
            with self.assertRaises(ValueError):
                decide(rows, bad)
        for invalid in (rows[:2], [[0]*7]*3, [[0]*9]*3, [weak, strong, [float("nan")]*8],
                        [weak, weak, [float("inf")]*8]):
            with self.assertRaises(ValueError):
                decide(invalid, 0)

    def test_masking_changes_program_without_overriding_missing(self):
        # 5 / 3 is inexact. 3 - 5 is negative. The next choice is 5 - 3.
        scores = [[1, 0, 0, 2, 3, 0, 4, 0]]*3
        for mask, index in ((False, 4), (True, 1)):
            for bypass in (False, True):
                self.assertEqual(self.mask.select(scores, (5, 3), Python, mask, bypass), (bypass, index))
        self.assertEqual(self.mask.select(scores, (6, 3), Python, True, False), (False, 4))
        self.assertEqual(self.mask.select(scores, (5, 0), Python, True, True), (True, 1))
        tie = [[0, 1, 2, 2, 3, 0, 4, 0]]*3
        self.assertEqual(self.mask.select(tie, (5, 3), Python, True, True), (True, None))
        self.assertEqual(self.mask.select(tie, (5, -1), Python, True, True), (False, None))
