from dataclasses import replace
import json
from pathlib import Path
import os
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'experiments'))
import action_evidence as action
import mixed_checks


class CaptureTests(unittest.TestCase):
    def test_qualify_strict(self):
        native = tuple(action.inquiry.Proposal(arm, seed, "pin", (), (), 1,
                                              (0., 1.), "rust", 0.)
                       for arm, seed in action.ROSTER)
        torch = tuple(replace(p, backend="torch", max_qualification_error=None)
                      for p in native)
        self.assertEqual(action.qualify(torch, native), 0.)
        for altered in (
            replace(native[0], boundary_id=2),
            replace(native[0], logits=(0., float("nan"))),
            replace(native[0], logits=(0., 1.01)),
            replace(native[0], backend="torch"),
            replace(native[0], max_qualification_error=1.),
        ):
            with self.assertRaises(ValueError):
                action.qualify(torch, (altered, *native[1:]))
        tied = replace(torch[0], logits=(0., 0.))
        opposite = replace(native[0], logits=(0., 1e-6))
        with self.assertRaisesRegex(ValueError, "strict"):
            action.qualify((tied, *torch[1:]), (opposite, *native[1:]))
        self.assertFalse(action._permit(tied))

    @unittest.skipUnless(os.environ.get("INQUIRY_TEST_DLL") and
                         (Path(action.__file__).parent/"results/inquiry-controlled").is_dir(),
                         "Needs locally qualified inquiry and event checkpoints")
    def test_synthetic_and_open(self):
        long = " ".join(["coins"] * 94)
        synthetic = ["Ann had 2 coins.", "Bob found 3 coins.", long,
                     "How many coins does Ann have?", "Why?"]
        cases = [synthetic, *mixed_checks.inputs("open")[:2]]
        lines, semantic, clocks = action.encode(cases)
        old, old_evidence, _ = action.roles.encode(cases)
        self.assertEqual(semantic["event"], old_evidence)
        self.assertEqual([line.split("\t", 1)[1] for line in lines], old)
        self.assertEqual(json.loads(json.dumps(semantic)), semantic)
        self.assertEqual(clocks["inquiry"]["library"],
                         clocks["event"]["library"])
        rows = semantic["inquiry"]["rows"]
        self.assertEqual(rows[0][-1]["status"], "unsupported")
        self.assertEqual(len(rows[0]), 3)
        for case, line, row in zip(cases, lines, rows, strict=True):
            self.assertEqual(len(row), len(case) - 2)
            expected = []
            for pair in row:
                if pair["status"] != "ok":
                    continue
                for evidence in pair["native"]:
                    self.assertEqual(evidence["backend"], "rust")
                    self.assertTrue(all(t["address"][0] == pair["source"]
                                        for t in evidence["source"]))
                    self.assertTrue(all(t["address"][0] == pair["query"]
                                        for t in evidence["query"]))
                for arm in action.ARMS:
                    bits = sum(1 << action.SEEDS.index(p["seed"])
                               for p in pair["native"]
                               if p["arm"] == arm and p["logits"][1] > p["logits"][0])
                    self.assertEqual(bits, pair[arm + "_bits"])
                expected.append(f'{pair["turn"]},{pair["ordered_bits"]},{pair["anonymous_bits"]}')
            self.assertEqual(line.split("\t", 1)[0], ";".join(expected))
        again, repeated, _ = action.encode(cases)
        self.assertEqual(again, lines)
        self.assertEqual(repeated["inquiry"]["projection_sha256"],
                         semantic["inquiry"]["projection_sha256"])


if __name__ == "__main__":
    unittest.main()
