"""Public benchmark contracts on invented examples. No model, dataset or network needed."""
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import public_chat as bench
import public_reach as reach


class PublicTests(unittest.TestCase):
    def test_answer_values_are_typed_and_fractions_are_exact(self):
        self.assertEqual(bench.parse("-3/4"), Fraction(-3, 4))
        self.assertEqual(bench.parse("0.125."), Fraction(1, 8))
        self.assertEqual(bench.parse(" TRUE "), "true")
        self.assertNotEqual(bench.parse("1"), bench.parse("True"))
        self.assertNotEqual(bench.parse("0"), bench.parse("False"))
        self.assertIsNone(bench.parse("1/0"))
        self.assertIsNone(bench.parse("I'd say 8."))

    def test_only_explicit_single_answers_score(self):
        self.assertEqual(bench.extract("I get 15/2 bottles from 3 × 5 ÷ 2."), Fraction(15, 2))
        self.assertEqual(bench.extract("I get 15 from 3 × 5."), 15)
        self.assertEqual(bench.extract("At 15 miles per day for 2 days, that would be 30 miles."), 30)
        self.assertEqual(bench.extract("That's 4 pages in half an hour at 8 pages per hour."), 4)
        for reply in ("I get 2 + 8 from 5 × 2.", "That's 5 eggs in all, with room for 2 more.",
                      "Which of the 4 do you mean?", "2 × 4 = 8", "There are 3 possibilities.",
                      "I get 12 cups from 4 × 3.\nOr maybe 6.", "I get 6 cups from 4 + 2."):
            self.assertIsNone(bench.extract(reply), reply)

    def test_can_only_load_pinned_questions_and_separate_the_labels(self):
        raw = json.dumps([dict(Body="A narrative. ", Question=" How many?", Answer=12,
                               Equation="secret", Type="secret")]).encode()
        with tempfile.TemporaryDirectory() as tmp, patch.object(bench, "DATA", Path(tmp)), \
                patch.dict(bench.PINS, SVAMP=("fixture", 1, sha256(raw).hexdigest())):
            path = Path(tmp)/"SVAMP.json"
            path.write_bytes(raw)
            self.assertEqual(bench.cases("SVAMP"), [("A narrative. How many?", 12)])
            path.write_bytes(raw+b" ")
            with self.assertRaises(ValueError):
                bench.cases("SVAMP")

    def test_control_and_summary_do_not_reward_fast_misses(self):
        self.assertEqual(bench.controls([("True or False", "false"), ("1 2", 1)]),
                         dict(constant_one_or_true=1, last_literal=1))
        stats = bench.summary([("correct", 8), ("wrong", 2), ("unscored", 1)])
        self.assertEqual(stats["all_replies"], dict(p50_ms=2, p95_ms=8))
        self.assertEqual(stats["correct_only"], dict(p50_ms=8, p95_ms=8))
        self.assertEqual(stats["total_ms_per_correct"], 11)
        self.assertIsNone(bench.summary([("wrong", 7)])["total_ms_per_correct"])

    def test_reachability_uses_distinct_positions_and_no_zero_divisor(self):
        current, extra = reach.choices((3, 5))
        self.assertEqual(current, {15})
        self.assertEqual(extra, {15, 8, 2, -2, Fraction(3, 5), Fraction(5, 3)})
        self.assertIn(5, reach.choices((3, 5, 3))[0])
        self.assertEqual(reach.choices((3, 5, 0))[0], {15, 0})
        self.assertIn(Fraction(15, 2), reach.choices((3, 5, 2))[0])
        stats = reach.ceiling([("Cost is 12%.", 12), ("3 by 5", 15), ("3 minus 5", -2)])
        self.assertEqual(stats, dict(items=3, ineligible=1, current=1, extended=2, additional=1))

    def test_compare_only_identical_correct_items(self):
        def report(codes):
            return dict(tasks={"sample": dict(source="pin", outcomes=codes, correct=codes.count("c"),
                                               elapsed_us=[200, 400, 800])})
        with patch.object(reach, "PINS", {"sample": ("fixture", 3, "pin")}):
            a, b = report("ccw"), report("ucc")
            result = reach.paired(a, b)
            self.assertEqual(result["counts"], dict(both=1, only_first=1, only_second=1))
            self.assertEqual(result["shared_ms"], [dict(p50_ms=.4, p95_ms=.4)]*2)
            disjoint = reach.paired(a, report("uwc"))
            self.assertEqual(disjoint["counts"]["both"], 0)
            self.assertEqual(disjoint["shared_ms"], [None, None])
            damaged = report("ucc")
            damaged["tasks"]["sample"]["elapsed_us"][1] = -1
            with self.assertRaises(ValueError):
                reach.paired(a, damaged)
            b["tasks"]["sample"]["source"] = "other"
            with self.assertRaises(ValueError):
                reach.paired(a, b)

    def test_saved_counts_follow_per_item_status_and_same_source(self):
        reports = []
        for mode in ("default", "participants", "qwen"):
            report = json.loads((bench.WEIGHTS/f"public_{mode}.json").read_bytes())
            self.assertEqual(report["mode"], mode)
            self.assertEqual(set(report["tasks"]), set(bench.PINS))
            combined = ""
            for key, (_, n, digest) in bench.PINS.items():
                result = report["tasks"][key]
                self.assertEqual((result["source"], result["total"]), (digest, n))
                self.assertEqual(len(result["elapsed_us"]), n)
                self.assertEqual(len(result["outcomes"]), n)
                self.assertLessEqual(result["truncated"], result["unscored"])
                combined += result["outcomes"]
                for status in ("correct", "wrong", "unscored"):
                    self.assertEqual(result[status], result["outcomes"].count(status[0]))
            for status in ("correct", "wrong", "unscored"):
                self.assertEqual(report["overall"][status], combined.count(status[0]))
            reports.append(report)
        for other in reports[1:]:
            counts = reach.paired(reports[0], other)["counts"]
            self.assertEqual(counts["both"] + counts["only_first"], reports[0]["overall"]["correct"])
            self.assertEqual(counts["both"] + counts["only_second"], other["overall"]["correct"])
