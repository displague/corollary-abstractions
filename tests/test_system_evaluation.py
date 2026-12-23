"""Fast checks on the assembled comparison. No weights, downloads or training."""

from dataclasses import replace
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))
from rate_relation import Address, Relation
import system_cases as cases
import system_evaluation as runner
import system_worker as worker


class ComparisonTests(unittest.TestCase):
    def test_recompute_saved_summary_and_blind_seals(self):
        report = runner.saved()
        data = report["evidence"]
        self.assertEqual(cases.reference()[0], data["frozen_qwen"])
        inputs = cases.pinned(HERE/"integration_inputs.json", cases.INTEGRATION)
        self.assertEqual(data["supplied_roles"], cases.supplied(inputs))
        seals = {
            "default": "66d7fa13fe75016a877ffe3d10e31d8a747ad48f9fc6c11921a165b74dc546ca",
            "participants": "bd1fa6b8a8f139bff1ad0f3951dba172e748989fd510059fd645403ef3f9ab3e",
            "people": "d1455c33cb2c913c20b3011b6f1ac3a010718b04dff24d8514368d2d204f0944",
        }
        seals["composed"] = seals["people"]
        for name, result in data["results"].items():
            self.assertEqual(result["integration"]["seal"], seals[name])
            self.assertEqual(result["scripts"]["protected_failed"], [])
            self.assertEqual(result["public"]["formal"]["total"], 500)
            self.assertEqual(result["public"]["language"]["total"], 1250)
            self.assertEqual(sum(row["histories"] for row in report["costs"][name]["groups"].values()), 1876)
        self.assertEqual(data["versus_people"]["corrections"]["counts"], {"u>c": 2})
        before, after = (data["results"][k] for k in ("people", "composed"))
        for group in ("reply_hashes", "state_hashes"):
            changed = {k for k in before[group] if before[group][k] != after[group][k]}
            self.assertEqual(changed, {"corrections"})

    def test_report_can_be_inspected_without_torch(self):
        result = subprocess.run([sys.executable, "-B", "-S", str(HERE.parent/"evaluate.py"), "--saved"],
                                capture_output=True, text=True, check=True)
        self.assertIn("No live evaluation", result.stderr)
        self.assertIn("participants", result.stdout)
        self.assertIn("supplied roles", result.stdout)

    def test_marker_cannot_come_from_an_ingredient_or_input_share(self):
        manifest = {"probes": {"recipe": [("ask", "3 eggs")]}}
        for text, mark in (("I get 3 eggs from 12 × 3 ÷ 12.", "+"),
                           ("For my share of 12 cookies, that works out to 3 eggs.", "+"),
                           ("For my share of 3 eggs, that works out to 9 eggs.", "x"),
                           ("I get 3 pins from 12 × 3 ÷ 12.", "x"),
                           ("Did you say 3 eggs?", "x")):
            self.assertEqual(cases.probe_scores([[text]], manifest)["recipe"], mark)
        self.assertIsNone(cases.public.extract("For my share of 12 cookies, that works out to 3 eggs."))

    def test_unsupported_digits_and_questions_stay_visible(self):
        replies = [["I see 4 units."], ["I get 2 pins from 1 × 2."], ["Sorry."]]
        keys = [{"kind": "absent", "answer": None}]*2 + [{"kind": "whole", "answer": 6}]
        with patch.object(cases, "pinned", return_value=keys):
            result = cases.people_scores(replies)
        self.assertEqual(result["codes"], "d!u")
        self.assertEqual(result["unknown_unparsed_digits"], 1)
        self.assertEqual(result["extra"], 1)
        self.assertEqual(runner.surface([["Which?", "I see 4 units."]])["question_marks"], 1)

    def test_wrong_order_and_missing_rows(self):
        counts = cases.transitions("ccwu", "wcuc")
        self.assertEqual(counts["counts"], {"c>w": 1, "w>u": 1, "u>c": 1})
        self.assertNotEqual(counts["paired_sha256"], cases.transitions("cwcu", "cuwc")["paired_sha256"])
        with self.assertRaises(ValueError):
            cases.transitions("cw", "c")
        groups = {"sample": [("hello",)]}
        valid = (1, [4], ["hi"], [None])
        for invalid in ([], [valid, valid], [(0, *valid[1:])],
                        [(1, [4], ["hi"], [])], [(1, [4], [False], [None])]):
            with self.assertRaises(ValueError):
                runner.unpack(groups, invalid)

    def test_worker_receives_only_ordered_user_turns(self):
        groups = {"a": [["first", "second"]], "b": [["last"]]}
        fake = {"name": "default", "rows": [[1, [5], ["z"], [None]], [1, [1, 1], ["x", "y"], [None]*2]]}
        with patch.object(runner.subprocess, "run") as run:
            run.return_value.stdout = json.dumps(fake)
            replies, _, _ = runner.capture("default", groups, True)
            self.assertEqual(json.loads(run.call_args.kwargs["input"]), [["last"], ["first", "second"]])
            self.assertEqual(replies, {"a": [["x", "y"]], "b": [["z"]]})

    def test_wrong_pins_and_missing_public_task_fail(self):
        with self.assertRaises(ValueError):
            cases.pinned(HERE/"integration_inputs.json", cases.LABELS)
        with self.assertRaises(ValueError):
            cases.totals({"SVAMP": "u"*1000})
        with self.assertRaises(ValueError):
            cases.counts("cc?")
        with self.assertRaises(ValueError):
            worker.assembly("unknown")


class RelationTests(unittest.TestCase):
    def setUp(self):
        self.lines = ["2 units cost 3 credits", "Ada has 5", "Now 7", "How much?"]
        self.spans = [[(0, 1), (13, 14)], [(8, 9)], [(4, 5)], []]
        self.rate = (Address(1, 2), Address(1, 1))
        self.state = Relation((self.rate,), (("ada", Address(2, 1)), ("ada", Address(3, 1))))

    def test_owner_revision_and_inverse_check(self):
        self.assertIsNone(self.state.answer("other", self.lines, self.spans))
        claim = self.state.answer("ada", self.lines, self.spans)
        self.assertEqual(claim.value, Fraction(21, 2))
        self.assertTrue(self.state.verifies("ada", self.lines, self.spans, claim))
        for change in (dict(value=11), dict(owner="other"), dict(amount=Address(2, 1)),
                       dict(output=self.rate[1])):
            self.assertFalse(self.state.verifies("ada", self.lines, self.spans, replace(claim, **change)))

    def test_missing_literal_duplicate_and_future_evidence(self):
        self.assertIsNone(self.state.answer("ada", ["Two units cost 3 credits", *self.lines[1:]], self.spans))
        self.assertIsNone(self.state.answer("ada", ["0 units cost 3 credits", *self.lines[1:]], self.spans))
        displaced = [self.lines[0], "Ada has five panes and 12 spare", self.lines[-1]]
        original = Relation((self.rate,), self.state.observations[:1])
        self.assertIsNone(original.answer("ada", displaced, [self.spans[0], [(8, 12), (23, 25)], []]))
        self.assertIsNone(original.answer("ada", displaced, [self.spans[0], [(8, 12)], []]))
        with self.assertRaises(ValueError):
            self.state.answer("ada", self.lines[:-1], self.spans[:-1])
        with self.assertRaises(ValueError):
            Relation((self.rate,), self.state.observations[::-1])
        with self.assertRaises(ValueError):
            Relation((self.rate,), (("ada", self.rate[0]),))
        with self.assertRaises(ValueError):
            Address(1, -1)
