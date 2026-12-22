"""Synthetic length controls and isolated replay checks for ADR 0072."""

from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


LAST = ("Perhaps the floor is wet. Surely Pia's sack holds 4 peas.",
        "Surely the floor is wet. Perhaps Pia's sack holds 4 peas.")
FIRST = ("Surely Pia's sack holds 4 peas. Perhaps the floor is wet.",
         "Perhaps Pia's sack holds 4 peas. Surely the floor is wet.")
VARIABLE = ("Perhaps the floor is wet. Pia's sack holds 4 peas.",
            "The floor is wet. Perhaps Pia's sack holds 4 peas.")


def groups(left, right, keys=("bw", "bx")):
    return {k: [{"pairs": {"uncertain": pair}}] for k, pair in zip(keys, (left, right), strict=True)}


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional qualifier replay")
class QualifierLengthsTests(unittest.TestCase):
    def setUp(self):
        import qualifier_lengths
        self.replay = qualifier_lengths

    def test_equal_frames_fix_both_stops_and_the_position_of_the_amount(self):
        audit = self.replay.diagnostic(groups(LAST, FIRST))
        self.assertEqual(audit["counts"], dict(direct_shorter=0, control_shorter=0, tie=2,
                                               fixed_stops=2, fixed_amount=2))
        for key, stops, number in (("bw1", [5, 14], 12), ("bx1", [8, 14], 6)):
            left, right = audit["rows"][key+"/uncertain"]
            self.assertEqual(left, dict(length=8, stops=stops, number=number, total=15))
            self.assertEqual(left, right)

    def test_fixed_amount_can_still_leak_length_and_fixed_stops_can_hide_a_moved_amount(self):
        moved = ("Pia's sack now holds 4 peas. The floor is wet.",
                 "Pia's sack holds 4 peas now. The floor is wet.")
        cases = groups(VARIABLE, VARIABLE[::-1])
        cases["bx"].append({"pairs": {"deny": moved}})
        audit = self.replay.diagnostic(cases)
        self.assertEqual(audit["counts"], dict(direct_shorter=1, control_shorter=1, tie=1,
                                               fixed_stops=1, fixed_amount=2))
        self.assertEqual([r["length"] for r in audit["rows"]["bw1/uncertain"]], [7, 8])
        self.assertEqual([r["number"] for r in audit["rows"]["bx2/deny"]], [6, 5])

    def test_boundaries_and_invalid_quantities(self):
        self.assertEqual(self.replay.shape("Wet? Just 4 peas! Dry."),
                         dict(length=3, stops=[1, 5, 7], number=3, total=8))
        self.assertEqual(self.replay.shape("Just 4 peas")["length"], 3)
        for text in ("No peas.", "Only 4 peas. Then 2 more."):
            with self.assertRaises(ValueError):
                self.replay.shape(text)

    def test_only_new_cases_are_replayed_and_original_metadata_must_match(self):
        replay = self.replay
        self.assertNotEqual(replay.CASES, replay.trial.CASES)
        self.assertNotEqual(replay.OUTPUT, replay.trial.OUTPUT)
        old = groups(VARIABLE, VARIABLE, ("bu", "bv"))
        new = groups(LAST, FIRST)
        meta = dict(history="history", hashes={"seed": "weights"}, training={"arm": "train"}, sources={})
        files = {replay.trial.OUTPUT: dict(meta, cases="old"), replay.trial.CASES: old, replay.CASES: new}
        digests = {replay.trial.CASES: "old", replay.trial.OUTPUT: "original",
                   replay.trial.HISTORY: "history", replay.CASES: "new"}
        run = Mock(return_value=dict(meta, cases="new"))
        with (patch.object(Path, "read_bytes", lambda path: json.dumps(files[path]).encode()),
              patch.object(replay, "digest_lf", side_effect=digests.__getitem__),
              patch.object(replay.trial, "run", run)):
            result = replay.run()
            run.assert_called_once_with(False, cases_file=replay.CASES)
            self.assertEqual(result["previous"], "original")
            self.assertEqual(result["earlier_lengths"]["counts"]["direct_shorter"], 2)
            self.assertEqual(result["lengths"]["counts"]["tie"], 2)
            for key in meta:
                run.return_value = dict(meta, cases="new") | {key: "changed"}
                with self.subTest(key=key), self.assertRaises(ValueError):
                    replay.run()
            run.reset_mock()
            files[replay.trial.OUTPUT]["cases"] = "different"
            with self.assertRaises(ValueError):
                replay.run()
            run.assert_not_called()
