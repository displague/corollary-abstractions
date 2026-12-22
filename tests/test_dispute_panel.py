"""Synthetic owner votes for the clarification policies in ADR 0049."""

from dataclasses import asdict, replace
from importlib.util import find_spec
from itertools import permutations
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import CheckAssertion, Reading, ReportReading, request


@unittest.skipUnless(find_spec("torch"), "optional owner panel")
class DisputePanelTests(unittest.TestCase):
    def setUp(self):
        from owner_reader import Panel
        from scope_reader import DisputePanel
        self.models = [Mock() for _ in range(3)]
        self.original = Panel(self.models)
        self.conflict = DisputePanel(self.models, partial=False)
        self.combined = DisputePanel(self.models, partial=True)
        self.turn = request("Amy's vidlet holds 7 beads.")
        self.assertion = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        self.correction = replace(self.assertion, act="correct")

    def votes(self, *votes):
        for model, vote in zip(self.models, votes, strict=True):
            model.classify.return_value = vote

    def test_only_combined_policy_recovers_a_split_in_any_seed_order(self):
        expected = CheckAssertion(**asdict(self.assertion), split=True)
        for votes in permutations((self.assertion, self.correction, None)):
            with self.subTest(votes=votes):
                self.votes(*votes)
                self.assertIsNone(self.original.classify(self.turn))
                self.assertIsNone(self.conflict.classify(self.turn))
                self.assertEqual(self.combined.classify(self.turn), expected)

    def test_genuine_majority_precedes_partial_agreement(self):
        expected = CheckAssertion(**asdict(self.assertion), split=False)
        for panel in (self.conflict, self.combined):
            self.votes(self.assertion, self.correction, self.assertion)
            self.assertEqual(self.original.classify(self.turn), self.assertion)
            self.assertEqual(panel.classify(self.turn), expected)
            self.votes(self.correction, self.assertion, self.correction)
            self.assertEqual(panel.classify(self.turn), self.correction)

    def test_split_requires_identical_role_positions(self):
        for role in ("name", "unit", "number", "owner", "speaker"):
            with self.subTest(role=role):
                self.votes(self.assertion, replace(self.correction, **{role: 4}), None)
                self.assertIsNone(self.combined.classify(self.turn))

    def test_noninteger_owner_cannot_create_a_majority_or_split(self):
        # False and 0.0 both compare equal to the genuine owner address 0.
        for owner in (False, 0.0):
            for vote in (self.assertion, self.correction):
                with self.subTest(owner=owner, act=vote.act):
                    self.votes(self.assertion, replace(vote, owner=owner), None)
                    self.assertIsNone(self.conflict.classify(self.turn))
                    self.assertIsNone(self.combined.classify(self.turn))

    def test_integer_report_flags_cannot_create_a_majority(self):
        report = ReportReading("uncertain", "individual", "attributed", 5, 8, 7, 2, 0,
                               tentative=True, possible=False)
        for malformed in (replace(report, tentative=1), replace(report, possible=0)):
            self.votes(report, malformed, None)
            self.assertIsNone(self.conflict.classify(self.turn))
            self.assertIsNone(self.combined.classify(self.turn))

    def test_abstention_does_not_ignore_a_dissenting_third_vote(self):
        for dissent in ("other", replace(self.assertion, act="deny"),
                        replace(self.assertion, act="uncertain"), replace(self.correction, owner=4)):
            with self.subTest(dissent=dissent):
                self.votes(self.assertion, self.correction, dissent)
                self.assertIsNone(self.combined.classify(self.turn))

    def test_only_direct_individual_assert_and_correct_can_form_a_split(self):
        a, c = self.assertion, self.correction
        for votes in ((None, None, a), (None, None, c), (None, None, None),
                      (a, replace(c, act="deny"), None), (replace(a, act="uncertain"), c, None),
                      (replace(a, scope="class", owner=-1), replace(c, scope="class", owner=-1), None),
                      (replace(a, source="attributed", speaker=1),
                       replace(c, source="attributed", speaker=1), None)):
            with self.subTest(votes=votes):
                self.votes(*votes)
                self.assertIsNone(self.combined.classify(self.turn))

    def test_other_majorities_and_unanimous_delegation_stay_unchanged(self):
        report = ReportReading("uncertain", "individual", "attributed", 5, 8, 7, 2, 0,
                               tentative=True, possible=False)
        for panel in (self.conflict, self.combined):
            for reading in (report, replace(self.assertion, act="deny"),
                            replace(self.assertion, scope="class", owner=-1)):
                self.votes(reading, None, reading)
                self.assertEqual(panel.classify(self.turn), reading)
            self.votes("other", None, "other")
            self.assertIsNone(panel.classify(self.turn))
            self.votes("other", "other", "other")
            self.assertEqual(panel.classify(self.turn), "other")
