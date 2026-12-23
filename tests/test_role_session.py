"""Mock-only chat retention. Never load a model or open a public question."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, Mock, patch

from experiments import role_session as session

with patch.object(sys, "path", [str(Path(session.__file__).parent), *sys.path]):
    import whole_chat


def reader(value):
    return SimpleNamespace(infer=Mock(return_value=value))


class FakeChat:
    def __init__(self, candidate=None):
        self.candidate = candidate
        self.local = False
        self.scale = SimpleNamespace(assist=False)
        self.profile = "reuse"
        self.reader = "loaded"
        self.problems = SimpleNamespace(status="loaded", native=None, _models=lambda: None)

    def _load(self):
        pass

    def _memory(self):
        return ""

    def reply(self, raw):
        if raw in ("local on", "local off"):
            self.local = raw == "local on"
            return raw
        if raw == "reset":
            if self.candidate:
                self.candidate.reset()
            return "OK"
        if self.candidate:
            result = self.candidate.reply(raw)
            if result is not None:
                return result[0]
        if raw == "Lose 2 and 3":
            return "6"
        if raw == "Preserve":
            return "True"
        return session.FALLBACK


class RoleSession(unittest.TestCase):
    def test_needs_three_independent_votes_and_exact_execution(self):
        vote = (7, (0, 0, 1))
        first = reader(vote)
        for models in ([first], [first]*3):
            with self.assertRaises(ValueError):
                session.Candidate(models)
        panel = session.Candidate(reader(vote) for _ in range(3))
        self.assertEqual(panel.reply("3 plus 4")[0], "7")
        panel.reset()
        with self.assertRaises(ValueError):
            panel.reply("4 plus 5")

    def test_equal_answers_from_different_programs_do_not_agree(self):
        for third in ((4, (2, 0, 1)), (4, None), ("missing", None), (None, None), (True, None)):
            panel = session.Candidate([reader((4, (0, 0, 1))), reader((4, (0, 0, 1))), reader(third)])
            self.assertIsNone(panel.reply("2 and 2"))
            for m in panel.models:
                m.infer.assert_called_once_with("2 and 2")

    def test_unanimous_missing_is_distinct_from_failed_execution(self):
        panel = session.Candidate(reader(("missing", None)) for _ in range(3))
        self.assertEqual(panel.reply("Insufficient")[0], "MISSING")
        panel = session.Candidate(reader((None, (3, 0, 1))) for _ in range(3))
        self.assertIsNone(panel.reply("5 divided by 4"))

    def test_paired_public_counts_scripts_and_no_retained_rows(self):
        first_turn = whole_chat.CASES[0].turns[0]

        def infer(q):
            if q == first_turn:
                return "missing", None
            if q in {"Gain 2 and 3", "Error 2 and 3", "Lose 2 and 3"}:
                return 5, (0, 0, 1)
            return None, None

        candidate = session.Candidate(SimpleNamespace(infer=infer) for _ in range(3))
        pins = {k: ("", n, "pin") for k, n in zip("abcd", (1000, 250, 250, 250), strict=True)}
        cases = {"a": [("Gain 2 and 3", 5), ("Error 2 and 3", 4), ("Lose 2 and 3", 6)],
                 "b": [], "c": [], "d": []}
        for name, (_, n, _) in pins.items():
            cases[name].extend([("Preserve", "true")]*(n-len(cases[name])))
        archive = MagicMock()
        archive.__truediv__.return_value.read_bytes.return_value = b'{"checkpoints":{}}'
        with (patch.object(session.public, "cases", side_effect=cases.__getitem__),
              patch.object(session.public, "PINS", pins), patch.object(session.public, "WEIGHTS", archive),
              patch.object(session.public, "files", return_value={}),
              patch.object(whole_chat, "cleared", return_value=True), patch.object(whole_chat, "capacities", return_value=[])):
            report = session._run(candidate, FakeChat, whole_chat)
        r = report["overall"]
        self.assertEqual((r["total"], r["changed"], r["gains"], r["losses"]), (1750, 3, 1, 1))
        self.assertEqual((r["unscored_to_correct"], r["unscored_to_wrong"], r["unscored_to_wrong_number"]), (1, 1, 1))
        self.assertEqual(r["fallback_changes"]["total"], 2)
        self.assertEqual((r["default"]["correct"], r["candidate"]["wrong"]), (1748, 2))
        self.assertNotEqual(r["default"]["outputs_sha256"], r["candidate"]["outputs_sha256"])
        self.assertEqual(report["tasks"]["c"]["changed"], 0)
        self.assertEqual(report["scripts"]["total"], 16)
        self.assertEqual(report["scripts"]["changed"], {whole_chat.CASES[0].name: [0]})
        self.assertEqual(report["scripts"]["changed_fallbacks"], 1)
        self.assertFalse(report["scripts"]["same_trace"])
        for text in (session.FALLBACK, "Gain 2 and 3", first_turn):
            self.assertNotIn(text, json.dumps(report))

    def test_state_leak_stops_timing(self):
        suite = SimpleNamespace(cleared=lambda c: False)
        with self.assertRaises(ValueError):
            session._reply(FakeChat(), "raw", 0, suite)


if __name__ == "__main__":
    unittest.main()
