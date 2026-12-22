"""Synthetic owner votes for the clarification policies in ADRs 0049 and 0050."""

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
        from scope_reader import DisputePanel, SupportedPanel
        self.models = [Mock() for _ in range(3)]
        self.original = Panel(self.models)
        self.conflict = DisputePanel(self.models, partial=False)
        self.combined = DisputePanel(self.models, partial=True)
        self.supported = SupportedPanel(self.models)
        self.strict = SupportedPanel(self.models, strict=True)
        self.turn = request("Amy's vidlet holds 7 beads.")
        self.assertion = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        self.correction = replace(self.assertion, act="correct")

    def votes(self, *votes):
        for model, vote in zip(self.models, votes, strict=True):
            model.classify.return_value = vote

    def test_partial_policies_recover_a_split_in_any_seed_order(self):
        expected = CheckAssertion(**asdict(self.assertion), split=True)
        for votes in permutations((self.assertion, self.correction, None)):
            with self.subTest(votes=votes):
                self.votes(*votes)
                self.assertIsNone(self.original.classify(self.turn))
                self.assertIsNone(self.conflict.classify(self.turn))
                for panel in (self.combined, self.supported, self.strict):
                    self.assertEqual(panel.classify(self.turn), expected)

    def test_supported_assertion_still_checks_with_an_abstention_or_same_roles(self):
        expected = CheckAssertion(**asdict(self.assertion), split=False)
        for third in (None, self.assertion, self.correction):
            with self.subTest(third=third):
                self.votes(self.assertion, third, self.assertion)
                self.assertEqual(self.supported.classify(self.turn), expected)
                self.assertEqual(self.strict.classify(self.turn), expected)

    def test_dissent_preserves_plain_assertion_but_blocks_strict_correction(self):
        a, c = self.assertion, self.correction
        report = ReportReading("uncertain", "individual", "attributed", 3, 6, 5, 0, 4,
                               tentative=True, possible=False)
        for dissent in (report, replace(a, source="attributed", speaker=4),
                        replace(a, scope="class", owner=-1), replace(a, act="deny"),
                        replace(a, act="uncertain"), replace(a, owner=4), replace(a, name=4),
                        replace(c, unit=4), replace(c, number=4), "other"):
            with self.subTest(dissent=dissent):
                self.votes(dissent, a, a)
                self.assertEqual(self.combined.classify(self.turn), CheckAssertion(**asdict(a), split=False))
                self.assertEqual(self.supported.classify(self.turn), a)
                self.assertEqual(self.strict.classify(self.turn), a)
                self.votes(c, c, dissent)
                self.assertEqual(self.supported.classify(self.turn), c)
                self.assertIsNone(self.strict.classify(self.turn))

    def test_strict_correction_requires_unanimity_even_with_an_abstention(self):
        c = self.correction
        split = CheckAssertion(**asdict(self.assertion), split=True)
        for third in (None, self.assertion, c):
            with self.subTest(third=third):
                self.votes(c, third, c)
                self.assertEqual(self.supported.classify(self.turn), c)
                self.assertEqual(self.strict.classify(self.turn), c if third == c else split)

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
        for panel in (self.conflict, self.combined, self.supported, self.strict):
            for reading in (report, replace(self.assertion, act="deny"),
                            replace(self.assertion, scope="class", owner=-1)):
                self.votes(reading, None, reading)
                self.assertEqual(panel.classify(self.turn), reading)
            self.votes("other", None, "other")
            self.assertIsNone(panel.classify(self.turn))
            self.votes("other", "other", "other")
            self.assertEqual(panel.classify(self.turn), "other")
