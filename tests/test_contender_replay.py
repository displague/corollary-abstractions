"""Synthetic checks for the paired historical research comparator."""
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parents[1] / "experiments"
sys.path.insert(0, str(HERE))
import contender_replay as replay


class ContenderTests(unittest.TestCase):
    def test_intersection_and_per_task_thinning_are_distinct(self):
        row = replay.covered(["a", "b"], {"a": "uuc", "b": "uuw"},
                             {"a": "wcu", "b": "ccw"})
        self.assertEqual(row["common"], dict(scored=1, old_wrong=1, new_wrong=1))
        self.assertEqual(row["uniform"], dict(scored=2, old_expected_wrong="1",
                                              new_expected_wrong="5/6"))
        self.assertEqual(row["original_error"], ["1/2", "2/5"])
        empty = replay.covered(["a"], {"a": "uu"}, {"a": "ww"})
        self.assertEqual(empty["original_error"], [None, "1"])
        self.assertEqual(empty["uniform"]["scored"], 0)

    def setUp(self):
        self.tasks = replay.cases.LANGUAGE + replay.cases.FORMAL
        self.pins = {task: ("test", 3, "pin") for task in self.tasks}
        self.patcher = patch.object(replay.cases.public, "PINS", self.pins)
        self.patcher.start()
        self.addCleanup(self.patcher.stop)

    def test_pairing_fallback_and_positions(self):
        old = dict.fromkeys(self.tasks, "cwu")
        new = dict.fromkeys(self.tasks, "ucc")
        result = replay.compare(old, new)
        self.assertEqual(result["paired"], {"cu": 4, "wc": 4, "uc": 4})
        for task, row in result["tasks"].items():
            self.assertEqual((row["lost"], row["gained"], row["fallback"]), (1, 2, "ccc"))
            self.assertEqual(row["transitions"], replay.cases.transitions(old[task], new[task]))
        self.assertEqual(result["fallback_arithmetic_control"]["all"]["correct"], 12)
        old[self.tasks[0]] = "wu"
        with self.assertRaisesRegex(ValueError, "Missing outcomes"):
            replay.compare(old, new)

    def test_historical_anchors_refuse_changed_grade_and_source(self):
        codes = dict.fromkeys(self.tasks, "cwu")
        totals = replay.cases.totals(codes)
        old = {key: True for key in ("candidate", "backend", "warmup_correct", "retention",
                                    "scripts", "incorrect_events", "lists")}
        old["tasks"] = {task: dict(totals[task], outcomes=codes[task], source="pin",
                                  outputs_sha256="hash", provisional_events=0, lost=0)
                        for task in self.tasks}
        old["overall"] = totals["all"]
        old["turns"] = {}
        self.assertEqual(replay.historical_codes(old, deepcopy(old)), codes)
        for field in ("source", "outcomes", "outputs_sha256", "provisional_events"):
            changed = deepcopy(old)
            changed["tasks"][self.tasks[0]][field] = "changed"
            with self.assertRaisesRegex(ValueError, field):
                replay.historical_codes(changed, old)

    def test_frozen_sources_refuse_changed_pins(self):
        with TemporaryDirectory() as name:
            directory = Path(name)
            tasks = {task: dict(total=3, source="pin") for task in self.tasks}
            old_text = json.dumps(dict(tasks=tasks))
            (directory / "requested_chat.json").write_text(old_text, encoding="utf8")
            evidence = dict(schedule=replay.runner.SCHEDULE, results={"composed": {}})
            digest = replay.cases.suite.digest(evidence)
            (directory / "assembled_assignments.json").write_text(
                json.dumps(dict(evidence=evidence, semantic_sha256=digest)), encoding="utf8")
            with (patch.object(replay, "RESULTS", directory),
                  patch.object(replay, "HISTORICAL_MODULES", {}),
                  patch.object(replay, "HISTORICAL_LEDGERS", {}),
                  patch.object(replay, "HISTORICAL_REPORT", sha256(old_text.encode()).hexdigest()),
                  patch.object(replay, "ASSEMBLED_SEMANTIC", digest)):
                self.assertEqual(replay.anchors()[0], json.loads(old_text))
                self.pins[self.tasks[0]] = ("test", 3, "wrong pin")
                with self.assertRaisesRegex(ValueError, "source schedule"):
                    replay.anchors()
                self.pins[self.tasks[0]] = ("test", 3, "pin")
                (directory / "requested_chat.json").write_text(old_text + " ", encoding="utf8")
                with self.assertRaisesRegex(ValueError, "Changed evidence"):
                    replay.anchors()

    def test_composed_anchors_refuse_changed_replies_states_or_order(self):
        rows = [["1"], ["2"], ["unknown"]]
        states = [[None], [None], [None]]
        datasets = {task: [("q1", Fraction(1)), ("q2", Fraction(1)), ("q3", Fraction(1))]
                    for task in self.tasks}
        replies = {task: deepcopy(rows) for task in self.tasks}
        traces = {task: deepcopy(states) for task in self.tasks}
        reference = dict.fromkeys(self.tasks, "ccc")
        codes = dict.fromkeys(self.tasks, "cwu")
        digest = replay.cases.suite.digest
        expected = dict(reply_hashes=dict.fromkeys(self.tasks, digest(rows)),
                        state_hashes=dict.fromkeys(self.tasks, digest(states)),
                        versus_qwen={task: replay.cases.transitions(reference[task], codes[task])
                                     for task in self.tasks},
                        public=replay.cases.totals(codes))
        self.assertEqual(replay.composed_codes(datasets, replies, traces, expected, reference), codes)
        task = self.tasks[0]
        changed = deepcopy(traces)
        changed[task][0] = ["other state"]
        with self.assertRaisesRegex(ValueError, "state"):
            replay.composed_codes(datasets, replies, changed, expected, reference)
        changed = deepcopy(replies)
        changed[task] = list(reversed(changed[task]))
        with self.assertRaisesRegex(ValueError, "replies"):
            replay.composed_codes(datasets, changed, traces, expected, reference)
        with self.assertRaisesRegex(ValueError, "schedules"):
            replay.composed_codes(datasets, replies, {}, expected, reference)
        changed = deepcopy(datasets)
        changed[task][0] = ("q1", Fraction(2))
        with self.assertRaisesRegex(ValueError, "grade positions"):
            replay.composed_codes(changed, replies, traces, expected, reference)


if __name__ == "__main__":
    unittest.main()
