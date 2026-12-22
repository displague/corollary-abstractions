"""No supplied roles are used for separate speaker votes through chat."""

from dataclasses import asdict
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import OpenReport, Reading, ReportReading, Speaker, SpeakerInput, request
from tests.test_fallback_trial import family


@unittest.skipUnless(find_spec("torch"), "optional trial")
class TrialTests(unittest.TestCase):
    def setUp(self):
        import separate_trial as trial
        from owner_reader import Panel
        self.trial = trial
        self.owner = Panel([Mock(), Mock(), Mock()])
        self.pointer = Panel([Mock(), Mock(), Mock()])
        self.methods = dict(trial.methods({"owners": self.owner}, self.pointer))
        self.case = family()

    def test_first_saved_name_can_be_a_bystander(self):
        t = request(self.case["turns"][3])
        shortcut = self.methods["first"]["speaker"]
        self.assertEqual(shortcut.classify(SpeakerInput(t, frozenset(("amy", "bo", "cal")))),
                         Speaker(t.tokens.index("cal")))
        self.assertIsNone(shortcut.classify(SpeakerInput(t, frozenset())))

    def test_each_comparison_reuses_the_same_owner_and_person_networks(self):
        self.assertEqual(len(self.methods), 10)
        self.assertEqual(self.methods["original"], {"owners": self.owner})
        for s, reader in zip(("11", "23", "47", ""), (*self.pointer.models, self.pointer), strict=True):
            suffix = "-"+s if s else ""
            for kind in ("late", "separate"):
                method = self.methods[kind+suffix]
                self.assertIs(method["speaker"], reader)
                self.assertIs(method["owners"].models, self.owner.models)
                self.assertEqual(method["owners"] is self.owner, kind == "late")

    def test_same_count_can_hide_a_new_speaker_mistake(self):
        def outcome(names):
            row = dict(complete=False, first=False, reverse=False, stable=True, answered=True,
                       swapped=False, wrong_names=1, wrong=1, report_writes=0, unsafe=0, people=names)
            return dict(rows={"toy1": {"present_original": row}})

        diff = self.trial.paired(outcome(["cal", None]), outcome([None, "cal"]), {"toy": [self.case]})
        self.assertEqual(diff["counts"]["extra_wrong_names"], 0)
        self.assertEqual(diff["names"]["new_wrong"], 1)
        self.assertEqual(diff["names"]["removed_wrong"], 1)

    def test_trace_separates_vacant_roles_from_an_accepted_answer(self):
        _, reports, _, _, _ = self.trial.scenario(self.case, 0, False)
        targets = {}
        for j, f in enumerate(reports):
            p = ReportReading(**asdict(self.trial.supplied(f)), tentative=bool(j), possible=False)
            for text in (f.text, f.text.lower()):
                targets[request(text)] = OpenReport(**dict(asdict(p), speaker=-1))
        for net in self.owner.models:
            net.classify.side_effect = lambda t, separate=False: targets[t] if separate else None
        groups = {"synthetic": [self.case]}
        result = self.trial.trace(groups, self.owner, self.methods["separate"]["owners"])
        self.assertEqual(result["counts"]["new_exact_frame"], 4)
        self.assertEqual(result["counts"]["late_decline"], 4)
        for net in self.pointer.models:
            net.classify.assert_not_called()
        # A direct seed cannot be converted into an unbound report.
        self.owner.models[0].classify.side_effect = lambda t, separate=False: (
            targets[t] if separate else Reading("ask", "class", "direct", 0, 2))
        with self.assertRaisesRegex(ValueError, "non-speaker"):
            self.trial.trace(groups, self.owner, self.methods["separate"]["owners"])
