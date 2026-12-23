"""Exercise the opening score with invented branches and in-memory captures."""
import json
import unittest
from unittest.mock import MagicMock, Mock, patch

from experiments.owner_replay import initial_facts_score as scoring


class InitialFactsScoreTest(unittest.TestCase):
    def test_adjacency_is_by_branch_and_uses_the_first_question_trace(self):
        rows = [
            dict(branches=["I agreed", "i agreed", "I later agreed", "They said I agreed"]),
            dict(branches=["Agreed", "I noted I agreed", "I then agreed", "I agreed"]),
        ]
        marks = [dict(branches=[dict(mine=p) for p in group])
                 for group in ((2, 2, 3, 4), (1, 4, 3, 2))]
        traces = []
        for prediction in (2, 1, 3, None, 1, 4, None, 2):
            step = dict(frame=dict(mine=prediction)) if prediction else None
            traces.extend(([None, None, step, None], [None, None, {}, None]))
        self.assertEqual(scoring.separated(rows, marks, traces), {
            "after_i": dict(total=5, correct=3),
            "other": dict(total=3, correct=2),
        })
        with self.assertRaises(ValueError):
            scoring.separated(rows, marks[:1], traces)

    def test_collisions_count_only_matching_owner_and_head_pairs(self):
        same = dict(owner="Nia", box="bin", modifier="red")
        marks = [dict(id="a", facts=[same, dict(owner="nia", box="Bin", modifier="blue")]),
                 dict(id="b", facts=[same, dict(owner="Rae", box="bin")]),
                 dict(id="c", facts=[same, same]),
                 dict(id="d", facts=[same, dict(owner="Nia", box="crate")])]
        labels = [dict(changed=i in (0, 2, 8, 10, 17, 19, 24, 26)) for i in range(32)]
        reports = {
            "strict": dict(primary=dict(codes="++++++++" "--------" "--??+-++" "????????")),
            "read": dict(primary=dict(codes="+" * 32), reviewed=dict(codes="?" * 32)),
        }
        self.assertEqual(scoring.collisions(marks, labels, reports), {
            "stories": ["a", "c"],
            "methods": {
                "strict": dict(right=11, wrong=3, unscored=2, changes=4, revised=2),
                "read": dict(right=0, wrong=0, unscored=16, changes=4, revised=0),
            },
        })
        self.assertEqual(scoring.collisions(marks[1::2], labels, reports)["stories"], [])

    def test_fresh_evaluation_supplies_the_study_roster_and_pins(self):
        directory = Mock()
        with patch.object(scoring.score, "runs", return_value=({}, {}, {})) as runs, \
                patch.object(scoring.score, "grade") as grade:
            self.assertIs(scoring.evaluate(directory, export=Mock()), grade.return_value)
        runs.assert_called_once_with(directory, cohort=scoring.fresh, arms=scoring.study.ARMS,
                                     variants=scoring.study.PINS)

    def test_capture_must_match_the_supplied_roster_and_pins(self):
        cohort = Mock(INPUTS="synthetic")
        roster = ("plain", "test")
        pins = {"test": "frozen"}
        sessions = [dict(ns=1, replies=[["ok", False]] * 4)] * 128
        header = dict(variants=pins, ledger=scoring.score.verbs.PIN,
                      lexicon=scoring.score.verbs.CACHE_PIN)
        capture = dict(inputs=cohort.INPUTS, header=header, methods=dict.fromkeys(roster, sessions),
                       traces={"test": [None] * 128})
        reference = dict(inputs=cohort.INPUTS, methods=dict(reference=sessions))
        directory = MagicMock()
        files = {"capture.json": capture, "reference.json": reference}
        directory.__truediv__.side_effect = lambda name: Mock(
            read_bytes=Mock(return_value=json.dumps(files[name]).encode()))
        methods, traces, _ = scoring.score.runs(directory, cohort=cohort, arms=roster, variants=pins)
        self.assertEqual(tuple(methods), (*roster, "reference"))
        self.assertEqual(tuple(traces), ("test",))
        for arms, variants in ((roster[::-1], pins), (roster, None), (roster, {"test": "different"})):
            with self.subTest(arms=arms, variants=variants), self.assertRaises(ValueError):
                scoring.score.runs(directory, cohort=cohort, arms=arms, variants=variants)

    def test_changed_development_capture_is_rejected_before_grading(self):
        directory = MagicMock()
        roster = scoring.study.ARMS
        pins = scoring.study.PINS
        with patch.object(scoring.score, "grade") as grade:
            for names, variants in ((roster[:-1], pins), (roster, dict(pins, joint="changed"))):
                capture = dict(inputs=scoring.opened.INPUTS, header=dict(variants=variants,
                               ledger=scoring.score.verbs.PIN, lexicon=scoring.score.verbs.CACHE_PIN),
                               methods=dict.fromkeys(names), traces=dict.fromkeys(roster[1:]))
                directory.__truediv__.return_value.read_bytes.return_value = json.dumps(capture).encode()
                with self.assertRaisesRegex(ValueError, "Wrong cohort"):
                    scoring.evaluate(directory, development=True)
            grade.assert_not_called()

    def test_displayed_replies_are_independent_of_session_timing(self):
        labels = [dict(answer=5, changed=False, user=False, other=False, target=0, slot=i % 2)
                  for i in range(8)]
        replies = [["ok", False]] * 3 + [["5", False]]

        def report(ns):
            return scoring.score.answers([dict(replies=replies, ns=ns)] * 8, labels, None)

        first, second = report(1_000_000), report(3_000_000)
        self.assertEqual(first["transcripts"], second["transcripts"])
        self.assertEqual(first["primary"]["codes"], second["primary"]["codes"])
        self.assertEqual(first["primary"]["ms_per_hit"], 1)
        self.assertEqual(second["primary"]["ms_per_hit"], 3)
