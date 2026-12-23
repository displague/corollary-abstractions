"""An abstention must not conceal a write or count as a fact."""
from copy import deepcopy
import unittest

from experiments.owner_replay import speech_score as score


class SpeechPairs(unittest.TestCase):
    def setUp(self):
        self.keys = [dict(owner="eva", box="tin", item="pins", kind="now", direct=1, other="deny")]
        self.rows = [dict(statements=["Eva denied 3 pins in the tin.", "Eva kept 3 pins in the tin."])]
        self.sessions = [dict(ns=1, replies=[("ok", False), (s, False)]) for s in ("Unknown", "3")]
        event = dict(act="assert", kind="now", count=3, owner="eva", item="pins", box="tin", evidence=[1])
        state = dict(index=1, lines=[event], heard=event, addresses=dict(item=4))
        self.traces = [[None, None], [state, dict(selected=[event], basis="“Eva kept 3 pins in the tin.”")]]

    def evaluate(self):
        return score.conversation(self.rows, self.keys, self.sessions, self.traces)

    def test_reversal_and_hidden_write(self):
        exact = self.evaluate()
        self.assertEqual(exact["answers"]["exact_pairs"], 1)
        self.assertEqual(exact["stored"]["pairs"], 1)
        self.traces[0][0] = deepcopy(self.traces[1][0])
        changed = self.evaluate()
        self.assertEqual(changed["answers"]["pairs"], 1)
        self.assertEqual(changed["answers"]["exact_pairs"], 0)
        self.assertEqual(changed["stored"]["negative"], 0)

    def test_no_digit_bearing_abstention(self):
        self.sessions[0]["replies"][1] = ("3 or 4", False)
        with self.assertRaises(ValueError):
            self.evaluate()

    def test_both_open_or_both_closed_cannot_pass(self):
        for value in (True, False):
            self.assertEqual(score.authority([[value, value]], self.keys)["pairs"], 0)
        with self.assertRaises(ValueError):
            score.authority([], self.keys)
