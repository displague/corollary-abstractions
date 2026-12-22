"""Verify scoring on synthetic inputs and replay published paired choices offline."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


if find_spec("torch"):
    here = Path(__file__).resolve().parents[1] / "experiments"
    with patch.object(sys, "path", [str(here), *sys.path]):
        import operation_trial as trial
        from operation_program import Python
        from quantity_literals import parse


@unittest.skipUnless(find_spec("torch"), "requires torch")
class TrialTests(unittest.TestCase):
    def test_bad_direction_disagreement_and_nonintegral_division(self):
        texts = [parse("4 to 9")] * 4
        gold = [(1, 1, 0), (1, 0, 1), (0, 0, 1), (2, 0, 1)]
        wrong = [(1, 0, 1), (1, 0, 1), None, (3, 0, 1)]
        result = trial.score(texts, [5, -5, 13, 36], wrong, Python, targets=gold,
                             mode=[(2, 0, 1)]*4, pairs=("a", "a", "b", "b"))
        self.assertEqual(result["selected"], 3)
        self.assertEqual(result["invalid_division"], 1)
        self.assertEqual(result["numeric_hits"], 1)
        self.assertEqual(result["wrong_number"], 1)
        self.assertEqual(result["operation"], 2)
        self.assertEqual(result["arguments"], 3)
        self.assertEqual(result["reverse_exact"], 0)
        self.assertEqual(result["pair_exact"], 0)

    def test_equation_does_not_get_credit_for_coincidental_number(self):
        t = parse("2 to 2")
        labels = [(0, 0, 1)]*2
        wrong = [(2, 0, 1)]*2
        scores = trial.score([t, t], [4, 4], wrong, Python, targets=labels,
                             mode=wrong, pairs=["a", "a"], formulas=[(0, 2, 2), None])
        self.assertEqual(scores["incidental"], 2)
        self.assertEqual(scores["matching_equation"], 0)
        self.assertEqual(scores["multi_step_hit"], 1)
        self.assertEqual(scores["other_single_step"], 1)
        self.assertEqual(scores["pair_numeric"], 1)
        self.assertEqual(scores["pair_exact"], 0)
        with self.assertRaisesRegex(ValueError, "Incomplete pairs"):
            trial.score([t], [4], wrong[:1], Python, targets=labels, mode=wrong, pairs=["a"])

    def test_differential_catches_an_always_write_implementation(self):
        class Unsafe(Python):
            @staticmethod
            def transition(tag, old, payload):
                if (tag, old, payload) == (1, -1, 1):
                    return payload
                return Python.transition(tag, old, payload)
        with self.assertRaisesRegex(ValueError, "transition"):
            trial.differential(Unsafe)

    def test_published_pair_scores_and_unanimity_from_individual_programs(self):
        record = json.loads(trial.RECORD.read_bytes())
        programs = record["probe_programs"]
        pairs, questions, labels, answers = zip(*trial.PROBES, strict=True)
        texts = [parse(q) for q in questions]
        mode = list(map(tuple, programs["mode"]))
        for name, rows in programs.items():
            choices = [tuple(p) if p else None for p in rows]
            metrics = trial.score(texts, answers, choices, Python, targets=labels, pairs=pairs, mode=mode)
            for key, count in metrics.items():
                self.assertEqual(record["fresh"][name][key], count, (name, key))
        for k, outcome in enumerate(programs["unanimous"]):
            votes = [programs[f"words-{s}"][k] for s in trial.SEEDS]
            self.assertEqual(outcome, votes[0] if votes[0] == votes[1] == votes[2] else None)

    def test_inspection_refuses_unsupported_inputs(self):
        for q in ("", "3,000 + 2", "a dozen", "1/2 of 8 trays"):
            self.assertEqual(trial.inspect(q, {}), {"status": "unsupported"})


if __name__ == "__main__":
    unittest.main()
