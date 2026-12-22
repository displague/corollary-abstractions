"""ADR 0060 speaker interventions with controlled scores and synthetic reports."""

from dataclasses import replace
from importlib.util import find_spec
from math import log
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import Reading, ReportReading, Speaker, SpeakerInput, request
from tests.test_fallback_trial import family


@unittest.skipUnless(find_spec("torch"), "optional speaker diagnostic")
class SpeakerOracleTests(unittest.TestCase):
    def setUp(self):
        import speaker_oracle
        self.oracle = speaker_oracle
        self.enterContext(patch("torch.load", side_effect=AssertionError("unexpected checkpoint")))
        self.case = family()
        self.turn = request(self.case["turns"][3])
        pos = self.turn.tokens.index
        self.goal = ReportReading("assert", "individual", "attributed", pos("vidlet"), pos("beads"),
                                  pos("7"), pos("amy"), pos("bo"), tentative=False, possible=False)

    def scores(self, *, label=None, low=(), class_prob=.81, vote=None):
        import torch
        from scope_reader import ASSERT, LABELS, ROLES
        if label is None:
            label = ASSERT
        vote = vote or self.goal
        intent = torch.full((1, len(LABELS)), -40.)
        intent[0, label] = log(class_prob)
        intent[0, (label+1) % len(LABELS)] = log(1-class_prob)
        links = torch.full((1, LIMIT, len(ROLES)), -40.)
        for j, role in enumerate(ROLES):
            pos = getattr(vote, role)
            prob = .59 if role in low else .61
            links[0, pos, j] = log(prob)
            links[0, (pos+1) % LIMIT, j] = log(1-prob)
        return intent, links

    def seed(self, **kwargs):
        from scope_reader import Detailed
        # Use the actual independent classifier with fixed head outputs and no network.
        net = Mock(vocab={}, return_value=self.scores(**kwargs))
        net.classify.side_effect = lambda turn: Detailed.classify(net, turn)
        return net

    def test_only_the_speaker_threshold_is_bypassed(self):
        decode = self.oracle.decode
        for low in (["speaker"], ["unit"], ["owner", "speaker"], ["name", "number", "speaker"]):
            with self.subTest(low=low):
                scores = self.scores(low=low)
                self.assertEqual(decode(*scores), (None, low))
                remaining = [r for r in low if r != "speaker"]
                expected = None if remaining else self.goal
                self.assertEqual(decode(*scores, speaker=self.goal.speaker), (expected, remaining))
                self.assertEqual(decode(*scores), (None, low))
        scores = self.scores(class_prob=.79, low=("speaker",))
        self.assertEqual(decode(*scores, speaker=self.goal.speaker), (None, ["class"]))
        self.assertEqual(decode(*self.scores()), (self.goal, []))

    def test_non_attributed_votes_ignore_the_supplied_address_and_unused_roles(self):
        from scope_reader import LABELS, ROLES
        p = self.goal
        for label, missing, expected in (
                (None, ROLES, "other"),
                (("assert", "individual", "direct"), ("speaker",),
                 Reading("assert", "individual", "direct", p.name, p.unit, p.number, p.owner)),
                (("ask", "class", "direct"), ("number", "owner", "speaker"),
                 Reading("ask", "class", "direct", p.name, p.unit))):
            with self.subTest(label=label):
                scores = self.scores(label=LABELS.index(label), low=missing)
                self.assertEqual(self.oracle.decode(*scores), (expected, []))
                self.assertEqual(self.oracle.decode(*scores, speaker=p.speaker), (expected, []))

    def test_supplied_speaker_never_masks_nonfinite_logits(self):
        for head, bad in ((0, float("inf")), (1, float("nan"))):
            scores = self.scores()
            scores[head].view(-1)[-1] = bad
            with self.assertRaisesRegex(ValueError, "Nonfinite"):
                self.oracle.decode(*scores, speaker=self.goal.speaker)

    def test_target_comparison_keeps_address_and_stance_errors_separate(self):
        from scope_reader import SPLIT
        p = self.goal
        target = replace(p, act="uncertain", tentative=True)
        wrong = replace(p, speaker=1, owner=2, name=3, unit=4, number=5)
        scores = self.scores(label=SPLIT[1], vote=wrong)
        errors = self.oracle.errors
        original, _ = self.oracle.decode(*scores)
        early, _ = self.oracle.decode(*scores, speaker=p.speaker)
        self.assertEqual(errors(original, target), ["name", "unit", "number", "owner", "speaker",
                                                    "tentative", "possible"])
        self.assertEqual(errors(early, target), ["name", "unit", "number", "owner", "tentative", "possible"])
        self.assertEqual(early, replace(original, speaker=p.speaker))
        self.assertEqual(errors(target, target), [])
        self.assertEqual(errors(None, target), ["decline"])
        self.assertEqual(errors("other", target), ["other"])

    def test_prevote_intervention_recovers_a_majority_but_not_every_seed(self):
        from owner_reader import Panel
        panel = Panel([self.seed(low=("speaker",)), self.seed(vote=replace(self.goal, speaker=1)),
                       self.seed(low=("owner", "speaker"))])
        result, trace = self.oracle.trace(panel, self.turn, self.goal)
        self.assertEqual(result, self.goal)
        self.assertEqual((trace["original"], trace["early"]), (["decline"], []))
        first, second, third = trace["seeds"]
        self.assertEqual(first["missing"], ["speaker"])
        self.assertEqual(second["original"], ["speaker"])
        self.assertEqual(third["remaining"], ["owner"])
        self.assertEqual(third["early"], ["decline"])
        with patch.object(panel, "classify", return_value="other"), self.assertRaisesRegex(ValueError, "panel"):
            self.oracle.trace(panel, self.turn, self.goal)
        with patch.object(panel.models[0], "classify", return_value="other"), self.assertRaises(ValueError):
            self.oracle.trace(panel, self.turn, self.goal)

    def test_panel_releases_are_not_all_exact_and_low_roles_overlap(self):
        from owner_reader import Panel
        # These heads always point at the first report's owner and object, even on the reversal.
        panel = Panel([self.seed(low=("speaker",)), self.seed(low=("speaker",)),
                       self.seed(low=("unit", "speaker"))])
        gold, early, details = self.oracle.interventions({"toy": [self.case]}, panel)
        self.assertEqual(len(gold), 4)
        self.assertEqual(gold[self.turn], self.goal)
        self.assertEqual(early[self.turn], self.goal)
        reverse = request(self.case["turns"][4])
        self.assertNotEqual(early[reverse], gold[reverse])
        counts = details["counts"]
        self.assertEqual((counts["original_decline"], counts["released"], counts["released_exact"]), (4, 4, 2))
        self.assertEqual((counts["low_speaker"], counts["speaker_only_low"], counts["low_unit"]), (12, 8, 4))

    def test_nonreports_never_get_an_intervention_and_stored_declines_do_not_fall_back(self):
        owner = Mock()
        late = self.oracle.Late({self.turn: self.goal})
        supplied = self.oracle.Supplied({self.turn: None}, owner)
        self.assertEqual(late.classify(SpeakerInput(self.turn, frozenset())), Speaker(self.goal.speaker))
        self.assertIsNone(supplied.classify(self.turn))
        owner.classify.assert_not_called()
        for j in (0, 5, 9):
            other = request(self.case["turns"][j])
            with self.assertRaises(AssertionError):
                late.classify(SpeakerInput(other, frozenset()))
            self.assertIs(supplied.classify(other), owner.classify.return_value)
            owner.classify.assert_called_once_with(other)
            owner.reset_mock()

    def test_duplicate_report_or_collision_with_a_nonreport_is_rejected(self):
        from owner_reader import Panel
        owner = Panel([self.seed()])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.oracle.interventions({"toy": [self.case, self.case]}, owner)
        self.case["turns"][9] = self.case["turns"][3].lower()
        with self.assertRaisesRegex(ValueError, "nonreport"):
            self.oracle.interventions({"toy": [self.case]}, owner)
