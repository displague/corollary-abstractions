"""Offline controls for the early role experiment."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import role_suggestions as roles


class EarlyRoles(unittest.TestCase):
    def test_preserve_open_result_and_independent_failure(self):
        report = roles.saved()
        data = report["evidence"]
        panel, tie = (data["arms"][k] for k in ("panel", "tie_break"))
        self.assertEqual((len(panel["lost"]), len(panel["gained"])), (60, 20))
        self.assertEqual(len(tie["verified"]), 160)
        self.assertEqual(tie["verified"], data["arms"]["length"]["verified"])
        self.assertEqual(len(data["arms"]["grammar"]["requested_target"]), 24)
        self.assertTrue(all(r["missed"] == 10 for r in data["layout"]["arms"].values()))
        tie["verified"].pop()
        with self.assertRaisesRegex(ValueError, "early role"):
            roles.validate(report)

    def test_ties_have_no_proper_name_vote(self):
        scores = [[0, 1, 1, 0], [0, 3, 0, 1], [1, 2, 0, 1]]
        record = dict(status="ok", token_addresses=[dict(start=3, end=7)],
                      seeds=[dict(seed=i, token_logits=[s])
                             for i, s in zip((11, 23, 47), scores, strict=True)])
        self.assertEqual(roles.ownership(record), [(3, 7, 6)])
        record["seeds"].reverse()
        with self.assertRaisesRegex(ValueError, "roster"):
            roles.ownership(record)

    def test_length_control_includes_tied_words_at_original_occurrences(self):
        wire = roles.length_proposals([["Rin met Ori and Pia.", "Why?"]])
        self.assertEqual(wire[0].split("\t")[0], "0,0,3,7;0,8,11,7;0,16,19,7")
