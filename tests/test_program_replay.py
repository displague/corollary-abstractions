"""Check replay receipts without loading a model, DLL or public archive."""
from fractions import Fraction
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "replay imports Torch")
class ProgramReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import program_replay
            cls.study = program_replay

    def test_retained_receipts(self):
        learned = self.study._ordered("asking_learned.json", self.study.LEARNED)
        grade = self.study._ordered("asking_grade.json", self.study.GRADE)
        self.assertEqual((len(learned["writers"]), learned["split"]["total"]), (6, 1000))
        self.assertEqual(len(grade["strict"]["codes"]), 96)
        with self.assertRaises(ValueError):
            self.study._ordered("asking_grade.json", self.study.LEARNED)

    def test_complete_hash_ignores_time_and_keeps_paths(self):
        replay = self.study.replay
        pair = ["Two quantities.", "How many?"]
        key = dict(intent="supported", value=Fraction(3))
        prefixes = [pair[:1], pair]*48
        groups = [("one", [pair], [key]), ("seven", prefixes, [key]*96), ("public", [pair], [key])]

        def row(lines):
            return dict(input=replay.public.history.digest(lines), ns=5, basis=None,
                        replies=["3"]*len(lines), traces=[None]*len(lines),
                        decisions=[None]*len(lines), paths=[{} for _ in lines])

        runs = {name: [row(lines) for lines in histories] for name, histories, _ in groups}
        earlier = row(pair)
        earlier.pop("paths")
        earlier["ns"] = None
        learned = dict(writers={"one": dict(digest=replay.ROLE._digest([earlier]))},
                       split=replay.public.score(runs["public"], [pair], [key["value"]]))
        grade = dict(strict=dict(codes="+"*96))

        def verify():
            with patch.object(self.study, "_ordered", side_effect=[learned, grade]):
                return self.study.verify(groups, runs)

        expected = verify()
        self.assertEqual(set(expected), set(runs))
        for name, rows in runs.items():
            rows[0]["ns"] += 1
            self.assertEqual(verify(), expected)
            with patch.dict(rows[0]["paths"][0], ask=False):
                self.assertNotEqual(verify()[name], expected[name])
            with patch.dict(rows[0], replies=["4"]*len(rows[0]["replies"])), self.assertRaises(ValueError):
                verify()
            with patch.dict(rows[0], paths=[]), self.assertRaises(ValueError):
                verify()
        with self.assertRaises(ValueError):
            runs.pop("one")
            verify()
