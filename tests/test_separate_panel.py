"""Do not let a separate speaker fool a class vote or a non-speaker role."""

from dataclasses import asdict, replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import OpenReport, Reading, ReportReading, request


@unittest.skipUnless(find_spec("torch"), "optional owner panel")
class SeparatePanelTests(unittest.TestCase):
    def setUp(self):
        from scope_reader import ASSERT
        self.turn = request("Tia says Bo's vidlet can hold 9 beads.")
        pos = self.turn.tokens.index
        self.label = ASSERT
        self.target = ReportReading("assert", "individual", "attributed", pos("vidlet"), pos("beads"),
                                    pos("9"), pos("bo"), pos("tia"), tentative=False, possible=False)
        self.frame = OpenReport(**dict(asdict(self.target), speaker=-1))

    def seed(self, *, label=None, proposal=None, low=(), bad=False):
        import torch
        from concepts import LIMIT
        from scope_reader import Detailed, LABELS, ROLES
        p = proposal or self.target
        intent = torch.zeros(1, len(LABELS))
        if "act" not in low:
            intent[0, self.label if label is None else label] = 12.
        scores = torch.zeros(1, LIMIT, len(ROLES))
        for j, name in enumerate(ROLES):
            if name not in low:
                scores[0, getattr(p, name), j] = 12.
        if bad:
            scores[0, 0, -1] = float("nan")
        reader = Detailed({}, "full")
        reader.forward = Mock(return_value=(intent, scores))
        return reader

    def test_split_positions_and_speaker_abstentions_only(self):
        from owner_reader import Panel
        from scope_reader import SeparatePanel
        models = [self.seed(), self.seed(proposal=replace(self.target, speaker=1)), self.seed(low=["speaker"])]
        self.assertIsNone(Panel(models).classify(self.turn))
        self.assertEqual(SeparatePanel(models).classify(self.turn), self.frame)
        self.assertEqual(models[0].classify(self.turn), self.target)
        self.assertIsNone(models[-1].classify(self.turn))
        self.assertIsNone(self.seed(bad=True).classify(self.turn, separate=True))
        for field in ("act", "owner", "number", "unit", "name"):
            self.assertIsNone(self.seed(low=[field]).classify(self.turn, separate=True))
        changed = replace(self.target, owner=1)
        self.assertIsNone(SeparatePanel([models[0], self.seed(proposal=changed),
                                         self.seed(low=["owner"])]).classify(self.turn))

    def test_only_the_four_detailed_labels_change(self):
        from scope_reader import FLAGS, LABELS, SeparatePanel
        for i, label in enumerate(LABELS):
            with self.subTest(label=i):
                reader = self.seed(label=i, low=["speaker"])
                original = reader.classify(self.turn)
                new = reader.classify(self.turn, separate=True)
                if i in FLAGS:
                    self.assertIsNone(original)
                    tentative, possible = FLAGS[i]
                    self.assertEqual(new, replace(self.frame, act=label[0],
                                                  tentative=tentative, possible=possible))
                else:
                    self.assertEqual(original, new)
                    if label and label[-1] == "attributed":
                        self.assertIsNone(new)
        self.assertIsNone(SeparatePanel([self.seed(label=i) for i in list(FLAGS)[:3]]).classify(self.turn))

    def test_preserve_unquantified_fallback_and_reject_malformed_seeds_before_counting(self):
        from scope_reader import SeparatePanel
        models = [Mock() for _ in range(3)]
        for model in models:
            model.classify.return_value = None
        panel = SeparatePanel(models)
        question = request("Which vidlet holds more beads?")
        self.assertIsNone(panel.classify(question))
        for model in models:
            model.classify.assert_called_once_with(question, separate=False)
        valid = replace(self.frame, owner=0)
        models[0].classify.return_value = valid
        for malformed in (replace(valid, owner=False), replace(valid, tentative=0)):
            models[1].classify.return_value = malformed
            self.assertIsNone(panel.classify(self.turn))

    def test_other_and_direct_votes_are_unchanged_even_with_a_vacant_third_vote(self):
        from scope_reader import LABELS, SeparatePanel
        direct = self.seed(label=LABELS.index(("assert", "individual", "direct")))
        other = self.seed(label=0)
        partial = self.seed(low=["speaker"])
        self.assertIsNone(SeparatePanel([other, other, partial]).classify(self.turn))
        self.assertIsNone(SeparatePanel([direct, other, partial]).classify(self.turn))
        expected = Reading("assert", "individual", "direct", self.target.name, self.target.unit,
                           self.target.number, self.target.owner)
        self.assertEqual(SeparatePanel([direct, direct, partial]).classify(self.turn), expected)
