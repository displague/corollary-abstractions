"""Adversarial replay checks. No training, downloaded data or reference model."""

from types import SimpleNamespace
import unittest

from experiments.owner_choice import audit, report, trial
from experiments.owner_choice.episodes import cases
from experiments.owner_choice.language import Prediction, read


class Trial(unittest.TestCase):
    def test_two_branches_from_one_prefix(self):
        c = SimpleNamespace(variant="regular", lines=("evidence",), question="Ask?",
                            state=1, replies=("A", "B"))
        calls = []

        def respond(lines, text, pending):
            calls.append((lines, text, pending))
            return Prediction("ask", ("ASK", False)) if not pending else Prediction(0, ("0", False))

        turns = list(trial.turns(c, respond, True))
        self.assertEqual([t[0] for t in turns], ["-", "0", "1"])
        self.assertEqual(calls, [(c.lines, "Ask?", None), (c.lines, "A", ("Ask?", "ASK")),
                                 (c.lines, "B", ("Ask?", "ASK"))])

    def test_visible_tokens_only(self):
        table = {
            "A": ("capacity", "pat", "jar", "beans", 0),
            "B": ("capacity", "kai", "jar", "beans", 9),
            "X": ("other", "pat", "jar", "peas", 3),
            "?": ("ask", None, "jar", "beans", None),
            "p": ("reply", "pat", None, None, None),
            "k": ("reply", "kai", None, None, None),
            "z": ("reply", None, None, None, None),
        }
        f = table.__getitem__
        self.assertEqual(read(f, "AXB", "?").action, "ask")
        for request, answer in (("p", 0), ("k", 9), ("z", "refuse")):
            self.assertEqual(read(f, "BXA", request, ("?", "ASK")).action, answer)
        self.assertIsNone(read(f, "AXB", "k").action)
        self.assertIsNone(read(f, "AXB", "?", ("?", "ASK")).action)

    def test_no_credit_for_blocked_children_or_supplied_snapshots(self):
        for is_reference in (False, True):
            rows, trace = trial.score(cases("pilot"), audit.expected("pilot"),
                                      lambda *_: Prediction("refuse", None), is_reference)
            result = report.summarize(rows, trace, 20, is_reference)
            self.assertEqual(result["actions"]["pairs"], 0)
            self.assertEqual(result["probes"]["correct"], 90)
            self.assertEqual(result["total"]["blocked"], 120)
            self.assertEqual(result["total"]["wrong"], 300)
            self.assertEqual(result["original_time"]["requests"], 300)
            self.assertEqual(len(result["wins"]), 420)
            if not is_reference:
                self.assertFalse(result["proofs"]["accepted"])
                self.assertEqual(result["proofs"]["probes"], 0)

    def test_failed_proof_blocks_children_even_for_a_perfect_action(self):
        rows, trace = trial.score(cases("fresh"), audit.expected("fresh"),
                                  lambda *_: Prediction("ask", None), False)
        result = report.summarize(rows, trace, 20, False)
        self.assertEqual(result["roles"]["initial"]["correct"], 60)
        self.assertEqual(result["proofs"]["errors"]["parent"], 120)
        self.assertEqual(result["proofs"]["correct"], 0)
        self.assertEqual(result["original_time"]["requests"], 420)
        self.assertEqual(result["total"]["unnecessary_asks"], 360)
        self.assertEqual(result["actions"]["pairs"], 0)
