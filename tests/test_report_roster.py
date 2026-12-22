"""Check that the retrospective filters only see records actually saved."""

from dataclasses import asdict, replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import Claim


@unittest.skipUnless(find_spec("torch"), "optional report analysis")
class RosterAuditTests(unittest.TestCase):
    def setUp(self):
        from report_roster import inspect
        self.expected = Claim("uncertain", "figlet", "eggs", 7, "max", "sue", "test")
        self.flags = False, True
        self.inspect = inspect

    def path(self, *, speaker="sue", name="figlet", saved=True):
        def fact(person, stored):
            claim = replace(self.expected, act="assert", owner=person, speaker=None)
            return dict(write=stored, decision=dict(claim=asdict(claim), status="saved"))

        got = replace(self.expected, speaker=speaker, name=name)
        d = dict(claim=asdict(got), tentative=False, possible=True, status="withheld")
        response = dict(decision=d, attributed=True, write=False)
        steps = [fact("max", True), fact("sue", saved), {}, {}, response]
        return dict(steps=steps, resumed=got == self.expected, wrong_replay=got != self.expected)

    def score(self, **kw):
        return self.inspect(self.path(**kw), self.expected, self.flags, "softly")

    def test_a_new_speaker_fails_even_with_an_exact_report(self):
        seen = self.score()
        self.assertTrue(seen["both"])
        self.assertFalse(seen["removed"])
        new = self.score(saved=False)
        self.assertEqual(new["outcome"], "right")
        self.assertFalse(new["person"])
        self.assertFalse(new["both"])

    def test_matching_only_the_speaker_cannot_filter_an_incorrect_object(self):
        result = self.score(name="bowl")
        self.assertEqual(result["differences"], ["name"])
        self.assertTrue(result["person"])
        self.assertFalse(result["both"])

    def test_distinguish_modifier_errors_from_an_unrelated_wrong_name(self):
        from report_roster import count
        examples = dict(a=self.score(speaker="softly"), b=self.score(speaker="elsewhere"),
                        c=self.score(speaker="softly", name="bowl"))
        rates = count(examples)
        self.assertEqual((rates["wrong_modifier"], rates["wrong_only_speaker"],
                          rates["wrong_modifier_only"]), (2, 2, 1))
        self.assertEqual(rates["wrong_person"], 0)

    def test_changed_stance_cannot_pass_a_success_record(self):
        path = self.path()
        path["steps"][4]["decision"]["tentative"] = True
        with self.assertRaises(ValueError):
            self.inspect(path, self.expected, self.flags, "softly")
