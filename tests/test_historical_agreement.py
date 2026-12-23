"""Independent replay controls, offline without model libraries."""
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import historical_agreement as bridge


class HistoricalAgreement(unittest.TestCase):
    @staticmethod
    def line(*values):
        return "\t".join(["f"*64]+["a"*64+":"+value for value in values])

    def test_changed_vote_and_correlation_are_not_hidden(self):
        line = self.line("btrue", "btrue", "-", "-", "n1", "btrue")
        expected = ["4", "2", "1", "-", "-", "-", "NoEvidence"]
        bridge.verify_decision(line, expected)
        for index, changed in ((1, "1"), (2, "4"), (3, "1"), (4, "0"), (5, "0")):
            with self.assertRaisesRegex(ValueError, "native"):
                bridge.verify_decision(line, expected[:index]+[changed]+expected[index+1:])

    def test_empty_answer_and_missing_voter_are_distinct(self):
        line = self.line(*(["-"]*6))
        bridge.verify_decision(line, ["0", "0", "0", "-", "-", "-", "Empty"])
        line = self.line("-", "n5", "-", "-", "-", "-")
        bridge.verify_decision(line, ["1", "1", "1", "1", "1", "-", "Equivalent"])
        with self.assertRaises(ValueError):
            bridge.verify_decision(line, ["1", "1", "1", "1", "1", "1", "Equivalent"])

    def test_no_text_or_grades_in_native_tape(self):
        wire = bridge.FROZEN.read_bytes().replace(b"\r\n", b"\n")
        bridge.check_wire(wire)
        lines = wire.splitlines()
        self.assertEqual(len(lines), 1750)
        for line in lines:
            self.assertRegex(line, br"^[0-9a-f]{64}(?:\t[0-9a-f]{64}:(?:-|btrue|bfalse|n-?[0-9]+(?:/[0-9]+)?)){6}$")
        with self.assertRaisesRegex(ValueError, "drift"):
            bridge.check_wire(b"\n".join(reversed(lines)))

    def test_six_sources_can_be_wrong(self):
        report = bridge.saved()
        results = report["evidence"]["controls"]
        self.assertEqual(results["immediate"], results["rechecked"])
        self.assertEqual(results["six"]["totals"]["language"]["wrong"], 10)
        self.assertEqual(report["history"]["evidence"]["comparison"]["oracle"]["all"], 1037)
        with self.assertRaisesRegex(ValueError, "Lost"):
            bridge.comparison(bridge.FROZEN.read_bytes().replace(b"\r\n", b"\n"),
                              report["decisions"][1:], report["history"], live=False)


    def test_consensus_cannot_promote_an_unsafe_reader(self):
        report = bridge.saved()
        report["history"]["eligibility"]["open_quorum"] = "research_only"
        with self.assertRaisesRegex(ValueError, "eligibility"):
            bridge.comparison(bridge.FROZEN.read_bytes().replace(b"\r\n", b"\n"),
                              report["decisions"], report["history"], live=False)
