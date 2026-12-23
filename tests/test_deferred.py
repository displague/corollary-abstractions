"""Core relations, literal identity, retained evidence and independent score controls."""

from dataclasses import replace
from fractions import Fraction
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))
from deferred_state import Frame
import deferred_scores as scores
import system_evaluation as runner
from rate_relation import Address


class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import deferred_reader as reader
        except ModuleNotFoundError as e:
            if e.name != "torch":
                raise
            raise unittest.SkipTest("requires Torch")
        cls.reader = reader

    def scan(self, text, units=()):
        # No dependency on a local EWT download or weights.
        with patch.object(self.reader, "english", return_value=set()), \
                patch.object(self.reader, "common", return_value={"three"}):
            return self.reader.scan(text, units)

    def rate(self):
        line = self.scan("Three coils take 12 meters.")
        links = tuple((n, "term") for n in line.numbers)
        read = self.reader.Decision("pair", links, (1, 4))
        return Frame().proposed(line, read, 1)

    def test_spans_preserve_word_number_and_reject_compounds(self):
        frame = self.rate()
        self.assertEqual([t.value for t in frame.terms], [3, 12])
        self.assertEqual([t.span for t in frame.terms], [(0, 5), (17, 19)])
        self.assertIsNone(self.scan("twenty-three coils"))
        self.assertIsNone(self.scan("3.25 coils"))
        self.assertIsNone(self.scan("one hundred meters"))
        self.assertIsNone(self.scan("3/4 coils"))
        self.assertIsNone(self.scan("3 8 coils"))

    def test_same_value_distinct_owners_revisions_and_inverse(self):
        frame = self.rate()
        line = self.scan("Aro has 6 coils, Ryn has 6 coils.", frame.units)
        read = self.reader.decode(line, "hold", ["other", "other", "<name0>", "other",
                                                 "other", "other", "<name1>", "other"])
        state = frame.proposed(line, read, 2)
        a = state.answer("name:aro", "meters")
        b = state.answer("name:ryn", "meters")
        self.assertEqual(a.value, Fraction(24))
        self.assertEqual(b.value, a.value)
        self.assertNotEqual(b.amount, a.amount)
        self.assertFalse(state.verifies("name:aro", "meters", b))
        self.assertFalse(state.verifies("name:aro", "meters", replace(a, value=Fraction(23))))
        self.assertIsNone(state.answer("name:unknown", "meters"))
        self.assertIsNone(state.answer("name:aro", "coils"))
        line = self.scan("Ryn has 9 coils.", frame.units)
        read = self.reader.Decision("revise", ((line.numbers[0], "name:ryn"),))
        revised = state.proposed(line, read, 3)
        self.assertFalse(revised.verifies("name:ryn", "meters", b))
        self.assertTrue(revised.verifies("name:aro", "meters", a))
        self.assertEqual(revised.answer("name:ryn", "meters").value, 36)
        self.assertEqual(len(revised.observations), 3)
        self.assertEqual(len(state.observations), 2)
        self.assertIsNone(state.proposed(line, read, 2))
        self.assertIsNone(state.proposed(line, replace(read, kind="hold"), 3))

    def test_rate_replacement_can_change_direction_without_swapping_evidence(self):
        frame = self.rate()
        amount = self.scan("I had 8 meters.", frame.units)
        frame = frame.proposed(amount, self.reader.Decision("hold", ((amount.numbers[0], "user"),)), 2)
        old = frame.answer("user", "coils")
        self.assertEqual(old.value, 2)
        correction = self.scan("8 meters per 5 coils", frame.units)
        read = self.reader.Decision("replace_pair", tuple((n, "term") for n in correction.numbers), (1, 4))
        new = frame.proposed(correction, read, 3)
        self.assertFalse(new.verifies("user", "coils", old))
        self.assertEqual(new.answer("user", "coils").value, 5)
        self.assertEqual(new.answer("user", "coils").output, Address(3, 2))
        self.assertIsNone(frame.proposed(correction, replace(read, units=(1, 1)), 3))
        self.assertIsNone(frame.proposed(correction, replace(read, kind="pair"), 3))

    def test_no_invented_owner_or_partial_update(self):
        frame = self.rate()
        line = self.scan("Aro has 4 coils and 5 meters.", frame.units)
        self.assertIsNone(line.owner("<name1>"))
        read = self.reader.Decision("hold", tuple(zip(line.numbers, ("name:aro", "group"))))
        self.assertIsNone(frame.proposed(line, read, 2))
        self.assertFalse(frame.observations)
        self.assertEqual(self.reader.decode(line, "ask:<name0>", ["other"]*len(line.words)),
                         self.reader.SKIP)


class EvaluationTests(unittest.TestCase):
    def test_units_for_all_registered_answer_renderers(self):
        for text, unit in (("I get 4 cards from 2 × 2.", "cards"),
                           ("For my share of 8 bags, that works out to 20 balls.", "balls"),
                           ("At 4 miles per day for 2 days, that would be 8 miles.", "miles"),
                           ("That's 6 shells in 2 days at 3 shells per day.", "shells"),
                           ("Did you ask for 8 miles?", None), ("12", None)):
            self.assertEqual(scores.cases.result_unit(text), unit)

    def test_complete_prospective_manifest(self):
        lines, keys = scores.load()
        seals = scores.seals()
        saved = runner.saved(extended=True)["evidence"]
        self.assertEqual(len(keys), 32)
        self.assertEqual(sum(map(len, lines)), 128)
        self.assertEqual(sum(len(k["facts"]) for k in keys), 120)
        self.assertEqual(set(seals), set(saved["results"]))
        self.assertEqual(saved["controls"]["order_only"]["pairs"], 8)
        candidate = saved["results"]["expanded"]
        fresh = candidate["fresh"]
        self.assertEqual(fresh["numeric"]["correct"], 5)
        self.assertEqual(fresh["number_and_unit"], 4)
        self.assertEqual(fresh["bad_write_histories"], [24])
        self.assertEqual(fresh["controls_on_deferred_claims"]["reverse"]["correct"], 0)
        self.assertEqual(fresh["numeric"]["extra"], 5)
        self.assertEqual(fresh["deferred_evidence"]["bad"], 1)
        base = saved["results"]["composed"]
        for k in ("reply_hashes", "state_hashes"):
            self.assertEqual({g for g in base[k] if base[k][g] != candidate[k][g]},
                             {"integration", "fresh", "contrast"})
        with patch.object(scores, "FREEZE", "0"*64), self.assertRaises(ValueError):
            scores.seals()

    def test_matched_owners_and_ledger(self):
        lines, keys = scores.load()
        for i, (history, key) in enumerate(zip(lines, keys, strict=True), 1):
            amounts, rates = {}, {}
            for t, value, unit, target in key["facts"]:
                self.assertTrue(1 <= t < len(history))
                self.assertIn(str(value), history[t-1])
                if target == "rate":
                    rates[unit] = value
                else:
                    amounts[target] = (unit, value)
            if key["answer"] is None:
                continue
            self.assertEqual(len(rates), 2)
            unit, amount = amounts[key["target"]]
            out, = rates.keys()-{unit}
            self.assertEqual(amount*rates[out], key["answer"]*rates[unit])
            self.assertIn(key["unit"], history[-1].casefold())
            if key["unit"] != out:
                self.assertEqual(i, 20)  # explicitly named alias for drawer clips
                self.assertIn(key["unit"], history[0])

    def test_bad_write_is_visible_after_reset_or_loss(self):
        frame = {"rates": [], "amounts": [("name:ria", [2, 1, [2, 4], 18, "pans", 4])],
                 "claim": None}
        key = {"facts": [[2, 18, "pans", "tim"]]}
        result = scores.evidence([None, ("deferred", frame), None], key)
        self.assertEqual((result["writes"], result["missed"], result["bad"]), (1, 1, 1))

    def test_identical_initial_weights_and_independent_files(self):
        a, b = [json.loads((HERE/f"results/deferred_{name}.json").read_bytes())
                for name in ("fit", "expanded")]
        self.assertEqual(a["vocab"], b["vocab"])
        self.assertEqual(b["training"]["augmented"], 2200)
        self.assertEqual(len({r["sha256"] for group in (a, b) for r in group["weights"].values()}), 6)
        for seed in (11, 23, 47):
            left, right = (g["weights"][f"pointer-{seed}"] for g in (a, b))
            self.assertEqual(left["initial"], right["initial"])


class ContrastTests(unittest.TestCase):
    def test_same_order_and_distinct_answers(self):
        import contrast_scores as contrasts
        lines, keys, seals = contrasts.load()
        self.assertEqual(len(seals), 10)
        self.assertEqual(len(lines), 24)
        same = [keys[i//2*2]["answer"] for i in range(len(keys))]
        self.assertEqual(contrasts.grade(same, keys)["pairs"], 0)
        self.assertEqual(contrasts.grade(same, keys)["correct"], 12)
        self.assertEqual(contrasts.grade([k["answer"] for k in keys], keys)["pairs"], 12)
        self.assertEqual(contrasts.grade([None]*24, keys)["unscored"], 24)
        wrong = [list(row) for row in lines]
        wrong[0][1] = wrong[0][1].replace("12", "18", 1)
        with self.assertRaises(ValueError):
            contrasts.validate(wrong, keys)
        with self.assertRaises(ValueError):
            contrasts.validate(lines[:-1], keys)
        with self.assertRaises(ValueError):
            contrasts.validate(lines, [keys[0], *keys[:-1]])

    def test_opened_component_scores_distinguish_a_missing_role(self):
        if find_spec("torch") is None:
            self.skipTest("requires Torch")
        import contrast_path
        import contrast_scores
        _, keys, _ = contrast_scores.load()
        linked = [tuple(sorted(k["owners"].items())) for k in keys]
        linked[0] = linked[0][:1]
        linked[1] = ()
        result = contrast_path.report(linked, keys)
        self.assertEqual((result["partial"], result["omitted"], result["complete"]), (1, 1, 11))
        saved = json.loads((HERE/"results/contrast_path.json").read_bytes())
        self.assertEqual(saved["collisions"], [])
        self.assertEqual(saved["panels"]["expanded"]["omitted"], 18)
        self.assertEqual(saved["panels"]["order"]["complete"], 0)
