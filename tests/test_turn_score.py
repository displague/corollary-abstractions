"""Regression checks for the complete denominators and independent reviews."""
from fractions import Fraction
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def report(stem):
    return json.loads((ROOT/"results"/("turn_"+stem+".json")).read_bytes())


class RetainedTests(unittest.TestCase):
    def test_every_final_answer_and_every_pair_counts(self):
        r = report("grade")
        self.assertEqual(r["interventions"], 48)
        self.assertEqual(set(r["split"]), set(r["removed"]))
        self.assertEqual(len(r["split"]), 17)
        for row in (*r["split"].values(), r["shared"], r["numeric"], r["wait"]):
            self.assertFalse(row["different_prefixes"])
            for field in ("strict", "reviewed"):
                m = row[field]
                self.assertEqual(len(m["codes"]), 48)
                self.assertEqual(m["right"]+m["wrong"]+m["unscored"], 40)
                self.assertEqual(m["coverage"], m["right"]+m["wrong"]+len(m["unsupported"]))
                self.assertEqual(m["confirmed_pairs"], [
                    i for i in m["pairs"] if all(m["codes"][j-1] == "+" or j in m["explicit"]
                                                 for j in (2*i-1, 2*i))])
                early = "prior_numbers" if field == "reviewed" else "strict_prior_numbers"
                spoiled = {(i+1)//2 for i, j in row[early]}
                self.assertEqual(m["quiet_pairs"], [j for j in m["confirmed_pairs"] if j not in spoiled])
        for mode in ("split", "removed"):
            for name in ("reviewed", "strict", "evidence"):
                self.assertEqual(r[mode]["full"][name], r[mode]["typed"][name])
        for name in ("full", "typed", "broken", "hidden", "generated", "repeat", "guarded"):
            row = r["split"][name]
            self.assertEqual(sum(row["program_stages"].values()), 48)
            self.assertEqual(row["program_stages"].get("executed", 0), len(row["evidence"]["selected"]))
            self.assertEqual(row["same_selection"], r["split"]["turn"]["same_selection"])

    def test_training_reproducibility_and_nonconstant_rust_inference(self):
        r, weights = report("measure"), report("fit")["weights"]
        self.assertEqual(len(weights), 15)
        self.assertEqual(len({v["sha256"] for v in weights.values()}), 15)
        self.assertEqual(r["fits"], report("grade")["fits"])
        for seed in (11, 23, 47):
            self.assertEqual(len({weights[f"{k}-{seed}"]["initial"] for k in r["panels"]}), 1)
        for row in r["panels"].values():
            self.assertLessEqual(max(row["drift"]), 1e-4)
            self.assertEqual(row["calls"], 6*row["cases"])
            self.assertTrue(0 <= row["retries"] < row["calls"])
            self.assertTrue(0 < row["admitted"] < row["cases"])
            self.assertGreaterEqual(len(row["admitted_programs"]), 2)
        self.assertGreater(r["calls"], r["retries"])
        self.assertEqual(len(r["rounds"]), 6)

    def test_public_adaptation_keeps_the_whole_denominator(self):
        a, b = report("public"), report("reference")
        self.assertEqual(a["source"], b["source"])
        self.assertEqual(a["schedule"], b["schedule"])
        local = a["local"]["methods"]
        self.assertEqual(set(local), set(report("grade")["split"]))
        for row in (*local.values(), b["reference"]):
            self.assertEqual(row["correct"]+row["wrong"]+row["unscored"], 1000)
            self.assertEqual(row["first_numbers"]+sum(row["first_other"].values()), 1000)
            self.assertEqual(row["unscored"], sum(row["final_other"].values()))
            self.assertEqual(row["correct"], row["outcomes"].count("c"))
        self.assertEqual(local["full"]["answers"], local["typed"]["answers"])
        self.assertEqual(report("width")["results"]["narrow"]["public"]["answers"], local["turn"]["answers"])
        for name, conditions in report("mask")["conditions"].items():
            self.assertEqual(conditions["unchanged"]["public"]["answers"], local[name]["answers"])
        self.assertEqual(sum(report("evidence")["inventory"].values()), 1000)
        for name, counts in report("evidence")["methods"].items():
            self.assertEqual(sum(counts["stages"].values()), 1000)
            self.assertEqual(sum(c.get("c", 0) for c in counts["by_grade"].values()), local[name]["correct"])

    def test_single_turn_and_prior_controls_include_known_failures(self):
        replay = report("replay")
        original = json.loads((ROOT/"results"/"typed_replay.json").read_bytes())["runs"]["words"]
        for name, broader in replay["broader"].items():
            for k in ("total", "correct", "wrong", "outputs_sha256", "unscored"):
                self.assertEqual(broader["public"]["report"]["overall"]["candidate"][k],
                                 original["report"]["overall"]["candidate"][k])
            self.assertEqual(broader["public"]["traces"], original["traces"])
            self.assertFalse(replay["scripts"][name]["changed"])
        self.assertEqual(replay["opened"]["full"], replay["opened"]["typed"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class BlindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import turn_score
        cls.g = turn_score

    def test_pin_and_contrast(self):
        g = self.g
        histories = g.capture.histories()
        keys = g.old.pinned("turn_keys.json", g.KEY)
        self.assertEqual(len(g.labels(histories, keys)), 48)
        self.assertEqual(len(g.old.pinned("turn_review.json", g.REVIEW)), report("grade")["distinct"])
        for change in (dict(value=False), dict(source=-1), dict(slots=[0, 0]), dict(op="none")):
            with self.assertRaises(ValueError):
                g.labels(histories, [dict(keys[0], **change), *keys[1:]])
        altered = [*histories]
        altered[1] = ["Other.", *histories[1][1:]]
        with self.assertRaisesRegex(ValueError, "contrast"):
            g.labels(altered, keys)

    def test_earlier_numbers_and_changing_prefixes_block_quiet_credit(self):
        g = self.g
        for original, expected in (("2.75", Fraction(11, 4)), ("3/2", Fraction(3, 2)), (None, None), (-1, -1)):
            self.assertEqual(g.annotation(original), expected)
        for bad in (False, True, 2.2, "true", "almost", "1/0"):
            with self.assertRaises(ValueError):
                g.annotation(bad)
        rows = [dict(replies=[x, "8"]) for x in ("5", "5", "OK", "Sure", "OK", "OK")]
        result = dict(strict=dict(confirmed_pairs=[1, 2, 3]), reviewed=dict(confirmed_pairs=[1, 2, 3]),
                      prior_numbers=[[1, 1], [2, 1]])
        g.summarize(result, rows, g.trial.loss.public_chat.extract)
        self.assertEqual(result["different_prefixes"], [2])
        self.assertEqual(result["reviewed"]["quiet_pairs"], [3])
        self.assertEqual(result["strict"]["quiet_pairs"], [3])

    def test_rejected_execution_cannot_count_as_a_memory_program(self):
        g = self.g
        step = dict(stage="program", present=True, choice=4)
        self.assertEqual(g.outcomes([dict(decisions=[step], traces=[None])]), {"unexecuted": 1})
        with self.assertRaises(ValueError):
            g.outcomes([dict(decisions=[step], traces=[dict(distance=1, op="add", slots=[0, 1])])])
