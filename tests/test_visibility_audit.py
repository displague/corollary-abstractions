"""Controls for the visibility bound. No training, network or model files needed."""

from collections import Counter
from fractions import Fraction
from hashlib import sha256
import importlib.util
from itertools import product
import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
import visibility_audit as audit  # noqa: E402


def saved(version):
    return json.loads((HERE / "results" / f"visibility_{version}.json").read_bytes())


class FiniteDecisionTests(unittest.TestCase):
    def test_pairwise_overlap_does_not_imply_a_common_choice(self):
        rows = [
            {"id": k, "tokens": ("F", "Q", "Q", "Q"), "assignments": 4,
             "solutions": [(v,) for v in choices], "changes": {"x": "2"}}
            for k, choices in enumerate(((1, 2), (2, 3), (1, 3), ()))
        ]
        stats, repeated = audit.summarize(rows)
        self.assertEqual(stats["joint"]["conflict_loss"], 1)
        self.assertEqual(stats["joint"]["impossible"], 1)
        self.assertEqual(stats["joint"]["attainable_rows_in_conflict"], 3)
        self.assertEqual(len(repeated[0]["covered"]), 2)
        self.assertNotIn(3, repeated[0]["covered"])
        # All three choices overlap in pairs, but nobody can get all three.
        self.assertEqual(stats["joint"]["best_overall"], 2)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            audit.summarize(rows + rows[:1])

    def test_keep_both_denominators_and_maximize_jointly(self):
        extracted = {"tokens": ("F", "Q"), "assignments": 2}
        rows = [
            dict(extracted, id="yes", changes={"mass": "2"}, solutions=[(1,)]),
            dict(extracted, id="ambiguous", changes={}, solutions=[(None,)]),
            dict(id="unread", changes={"mass": "3"}),
            dict(id="early decline", changes={}),
        ]
        stats, _ = audit.summarize(rows)
        self.assertEqual(stats["definite"]["best_overall"], 1)
        self.assertEqual(stats["unclear"]["best_overall"], 2)
        self.assertEqual(stats["joint"]["total"], 4)
        self.assertEqual(stats["joint"]["extracted"], 2)
        self.assertEqual(stats["joint"]["fixed_declines"], 1)
        self.assertEqual(stats["joint"]["best_overall"], 2)
        self.assertEqual(stats["joint"]["best_extracted"], 1)

    def test_exact_population_and_legal_witnesses(self):
        for version, letters in (("ab", "ab"), ("c", "c"), ("current", "abc")):
            report = saved(version)
            rows = report["rows"]
            ids = [f"{letter}{i:02}" for letter in letters for i in range(1, 41)]
            self.assertEqual([r["id"] for r in rows], ids)
            originals = []
            for letter in letters:
                file = HERE / f"natural_{letter}.json"
                raw = file.read_bytes().replace(b"\r\n", b"\n")
                self.assertEqual(sha256(raw).hexdigest(), report["question_sha256_lf"][file.name])
                originals.extend(json.loads(raw))
            choices = {}
            for row, original in zip(rows, originals):
                self.assertEqual({k: row[k] for k in original}, original)
                if "extraction_stop" in row:
                    self.assertNotIn("policies", row)
                    continue
                tokens = tuple(row["tokens"])
                self.assertEqual([i for i, t in enumerate(tokens) if t == "Q"], list(map(int, row["names"])))
                ops = [i for i, t in enumerate(tokens) if t in ("F", "S", "P", "G")]
                self.assertEqual(ops, list(map(int, row["factors"])))
                legal = set(product([None, *map(int, row["names"])], repeat=len(ops)))
                self.assertEqual(len(legal), row["assignments"])
                solutions = set(map(tuple, row["solutions"]))
                self.assertEqual(len(solutions), len(row["solutions"]))
                self.assertLessEqual(solutions, legal)
                self.assertEqual(row["policies"].keys(), report["policies"].keys())
                for policy, reading in row["policies"].items():
                    picks = tuple(reading["pointers"])
                    self.assertIn(picks, legal)
                    self.assertEqual(choices.setdefault((tokens, policy), picks), picks)
                    self.assertEqual(picks in solutions, reading["outcome"] in ("correct", "decline"))
            stats, repeated = audit.summarize(rows)
            self.assertEqual(stats, report["counts"])
            self.assertEqual(json.loads(json.dumps(repeated)), report["repeated"])
            for name, policy in report["policies"].items():
                counts = Counter(("miss" if r["changes"] else "decline")
                                 if "extraction_stop" in r else r["policies"][name]["outcome"]
                                 for r in rows)
                self.assertEqual(dict(counts), policy["outcomes"])
                self.assertLessEqual(counts["correct"] + counts["decline"], stats["joint"]["best_overall"])

    def test_the_two_retractions_then_and_now(self):
        old, now = (saved(v)["rows"][28:30] for v in ("ab", "current"))
        for first, second in (old, now):
            self.assertEqual((first["id"], second["id"]), ("a29", "a30"))
            self.assertEqual(first["tokens"], second["tokens"])
            self.assertNotEqual(first["names"], second["names"])
        self.assertEqual([r["solutions"] for r in old], [[[None, 9]], [[6, None]]])
        self.assertEqual([r["solutions"] for r in now], [[[1]], [[1]]])
        self.assertEqual([[p for p, d in r["policies"].items() if d["outcome"] == "correct"]
                          for r in old], [["47"], ["23"]])
        self.assertTrue(all(p["outcome"] == "correct" for r in now for p in r["policies"].values()))


@unittest.skipUnless(importlib.util.find_spec("torch"), "natural reader imports PyTorch")
class ActualDecoderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import compare_natural
        from natural_language import Question
        cls.reader = compare_natural
        cls.session = compare_natural.Session(None)
        cls.Question = Question

    def case(self, key, q, changes):
        row = {"changes": changes, "output": q.output}
        solutions = audit.assignments(self.reader, self.session, q, row)
        return dict(row, id=key, tokens=q.tokens, solutions=solutions,
                    assignments=(1 + len(q.names)) ** len(q.factors))

    def test_different_gold_plans_can_use_the_same_pointer(self):
        left = self.Question("density", ("F", "Q"), {1: "mass"}, {0: Fraction(2)})
        right = self.Question("density", ("F", "Q"), {1: "volume"}, {0: Fraction(3)})
        rows = [self.case("a", left, {"mass": 2}), self.case("b", right, {"volume": 3}),
                self.case("impossible", right, {"volume": 4})]
        stats, _ = audit.summarize(rows)
        self.assertEqual(stats["joint"]["best_overall"], 2)
        self.assertEqual(stats["joint"]["impossible"], 1)
        self.assertEqual(stats["joint"]["conflicting_groups"], 0)

    def test_equivalent_mentions_and_same_number_wrong_intent(self):
        tokens = ("F", "Q", "AND", "Q", "FIX")
        both = self.Question("rectangle area", tokens, {1: "length", 3: "length"}, {0: Fraction(2)})
        split = self.Question("rectangle area", tokens, {1: "length", 3: "width"}, {0: Fraction(2)})
        either = self.case("a", both, {"length": 2})
        width = self.case("b", split, {"width": 2})
        length = self.case("c", split, {"length": 2})
        self.assertEqual(either["solutions"], [(1,), (3,)])
        self.assertEqual(width["solutions"], [(3,)])
        self.assertEqual(length["solutions"], [(1,)])
        self.assertEqual(audit.optimum([either, width])["hits"], 2)
        self.assertEqual(audit.optimum([length, width])["hits"], 1)

    def test_ambiguous_control_every_assignment_forces_a_decline(self):
        # The magnitude of the volume change was never supplied. There is
        # one factor, two distinct names and no license to ignore either.
        q = self.Question("density", ("Q", "S", "AND", "Q"), {0: "mass", 3: "volume"},
                          {1: Fraction(2)})
        row = self.case("ambiguous", q, {})
        self.assertEqual(row["solutions"], [(None,), (0,), (3,)])
        stats, _ = audit.summarize([row])
        self.assertEqual(stats["unclear"]["forced_declines_after_extraction"], 1)

    def test_unused_input_dies_at_calculation(self):
        q = self.Question("density", ("F", "Q"), {1: "time"}, {0: Fraction(2)})
        self.assertEqual(q.reading({0: 1}).changes, {"time": 2})
        self.assertEqual(self.case("no route", q, {"time": 2})["solutions"], [])

    def test_scanner_positions_must_match_the_visible_alphabet(self):
        bad = self.Question("density", ("F", "Q"), {0: "mass"}, {0: Fraction(2)})
        with self.assertRaisesRegex(ValueError, "positions disagree"):
            self.case("bad", bad, {"mass": 2})


if __name__ == "__main__":
    unittest.main()
