"""Checks for the opened owner diagnostic, including optional weight replay."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))


class RoleFailureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import role_failure as diagnostic
        except ModuleNotFoundError as exc:
            if exc.name != "torch":
                raise
            raise unittest.SkipTest("requires Torch")
        cls.diagnostic = diagnostic
        cls.reader = diagnostic.reader

    def line(self, raw):
        with patch.object(self.reader, "english", return_value=set()), \
                patch.object(self.reader, "common", return_value=set()):
            return self.reader.scan(raw, ("boxes",))

    def test_omission_stage_uses_raw_actions_before_decode(self):
        reader, diagnostic = self.reader, self.diagnostic
        line = self.line("Aro has 4 boxes and Ryn has 8 boxes.")
        left, right = line.numbers
        good = reader.Decision("hold", ((left, "name:aro"), (right, "name:ryn")))
        wrong = reader.Decision("hold", ((left, "name:ryn"), (right, "name:aro")))
        actions = [{"action": kind} for kind in ("hold", "skip", "skip")]
        self.assertEqual(diagnostic.omission(actions, [good, reader.SKIP, reader.SKIP]),
                         "insufficient_hold_actions")
        actions[1]["action"] = "hold"
        self.assertEqual(diagnostic.omission(actions, [good, reader.SKIP, reader.SKIP]),
                         "invalid_hold_tags")
        self.assertEqual(diagnostic.omission(actions, [good, wrong, reader.SKIP]),
                         "role_disagreement")
        self.assertIsNone(diagnostic.omission(actions, [good, good, reader.SKIP]))

    def test_distance_ties_and_duplicate_owner(self):
        diagnostic = self.diagnostic
        # Names precede both quantities; both bijections cost the same.
        line = self.line("Aro and Ryn have 4 boxes and 8 boxes.")
        controls = diagnostic.controls(line)
        self.assertEqual(controls["order"], (("aro", 4), ("ryn", 8)))
        self.assertEqual(controls["nearest"], (("ryn", 4), ("ryn", 8)))
        self.assertEqual(controls["bijective_nearest"], ())
        self.assertEqual(diagnostic.mapping_shapes([controls["nearest"]], [controls["order"]]),
                         {"duplicate_owner": 1})

    def test_saved_ledger_partitions_every_omission(self):
        result = json.loads((HERE/"results/role_failure.json").read_bytes())
        rows, stages = result["rows"], result["omission_cases"]
        self.assertEqual([r["case"] for r in rows], list(range(1, 25)))
        seen = [i for ids in stages.values() for i in ids]
        self.assertEqual(len(seen), len(set(seen)))
        self.assertEqual(len(seen), 18)
        self.assertEqual(set(seen), {r["case"] for r in rows if not r["panel"]["learned"]["mapping"]})
        expected = json.loads((HERE/"results/contrast_path.json").read_bytes())
        self.assertEqual(result["results"]["learned"]["panel"], expected["panels"]["expanded"])
        for seed, categories in result["seed_omissions"].items():
            self.assertEqual(sum(result["invalid_hold_tags"][seed].values()),
                             result["seed_actions"][seed]["hold"])
            cases = [i for ids in categories.values() for i in ids]
            self.assertEqual(len(cases), len(set(cases)))
            self.assertEqual(set(cases), {r["case"] for r in rows if not r["seeds"][seed]["mappings"]["learned"]})

    def test_optional_frozen_replay(self):
        from mention_ewt import ARCHIVE
        import torch

        weights = HERE/"results/deferred-expanded"
        if not all((weights/f"pointer-{seed}.pt").is_file() for seed in self.reader.SEEDS) or not (ARCHIVE/"en_ewt-ud-train.conllu").is_file():
            self.skipTest("requires frozen expanded weights and EWT training archive")
        threads = torch.get_num_threads()
        try:
            torch.set_num_threads(1)
            with patch("socket.socket.connect", side_effect=AssertionError("Network")):
                replay = self.diagnostic.audit()
        finally:
            torch.set_num_threads(threads)
        saved = json.loads((HERE/"results/role_failure.json").read_bytes())
        self.assertEqual(json.loads(json.dumps(replay)), saved)


if __name__ == "__main__":
    unittest.main()
