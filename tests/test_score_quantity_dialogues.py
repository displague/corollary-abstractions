"""Hand-written checks of teacher forcing and replay, with no model or archive."""

from dataclasses import dataclass
import json
import unittest

from experiments.score_quantity_dialogues import evaluate


@dataclass(frozen=True)
class Text:
    words: tuple
    values: tuple


def parse(line):
    if not line:
        return None
    tokens = line.split()
    return Text(tuple("<num>" if t.isdigit() else t for t in tokens),
                tuple(int(t) for t in tokens if t.isdigit()))


def start(line):
    return dict(text=line, kind="new", pair=[0, 1])


class Scoring(unittest.TestCase):
    def test_pass_keeps_the_edited_plan_and_only_programs_are_saved(self):
        turns = [
            start("oranges 107 203 401"),
            dict(text="replace 107 with 809", kind="edit", slot=0, value=1),
            dict(text="pause", kind="pass"),
            dict(text="continue", kind="pass"),
        ]

        def predict(text, previous):
            if previous is None:
                return "new", 0, 1, -1
            if text.words[0] == "replace":
                return "edit", 0, 1
            self.assertEqual(previous, parse("oranges 809 203 401"))
            return ("pass",)

        report = evaluate([turns], predict, parse)
        self.assertEqual(report["whole_correct"], 1)
        self.assertEqual(report["edit_correct"], 1)
        self.assertEqual(report["exact"], 4)
        self.assertEqual(report["outcomes"][-1]["id"], "1.4")
        self.assertEqual(json.loads(json.dumps(report)), report)
        for secret in ("oranges", "107", "809"):
            self.assertNotIn(secret, json.dumps(report))

    def test_programs_and_all_values_matter_even_if_totals_are_equal(self):
        turns = [
            [dict(text="boxes 4 6 3 3", kind="new", pair=[1, 0], divisor=2)],
            [dict(text="packs 4 6 4 3", kind="new", pair=[0, 1], divisor=3)],
            [start("bags 4 6 3"), dict(text="change 7", kind="edit", slot=2, value=0)],
        ]
        answers = {"boxes": ("new", 0, 1, 3), "packs": ("new", 1, 2, 3),
                   "bags": ("new", 0, 1, -1), "change": ("pass",)}
        report = evaluate(turns, lambda t, _: answers[t.words[0]], parse)
        self.assertEqual(report["pair_correct"], 2)
        self.assertEqual(report["divisor_correct"], 2)
        self.assertEqual(report["with_divisor"], 2)
        self.assertEqual(report["with_divisor_correct"], 1)
        self.assertEqual(report["new_correct"], 1)
        self.assertEqual(report["missed"], 1)
        self.assertEqual(report["final_state_correct"], 0)

    def test_teaching_does_not_repair_replay_and_recovery_is_separate(self):
        dialogue = [start("boxes 4 9"), dict(text="change 5", kind="edit", slot=0, value=0)]

        def predict(text, previous):
            if text.words[0] == "boxes":
                return "edit", 1, 0
            if text.words[0] == "change":
                return ("edit", 0, 0) if previous else ("pass",)
            return "new", 0, 1, -1

        report = evaluate([dialogue, dialogue + [start("trip 6 7")]], predict, parse)
        self.assertEqual(report["new_as_edit"], 2)
        self.assertEqual(report["confusion"]["edit"]["edit"], 2)
        self.assertEqual(report["edit_correct"], 2)
        self.assertEqual(report["outcomes"][1]["rollout"], ["pass"])
        self.assertEqual(report["whole_correct"], 0)
        self.assertEqual(report["final_state_correct"], 1)

    def test_pair_credit_is_for_both_followups_under_teacher_forcing(self):
        a = [start("boxes 2 4"), start("take 3 5")]
        b = [start("bags 7 9"), dict(text="take 3 5", kind="edit", slot=1, value=1)]

        def predict(text, previous):
            if not previous:
                return ("pass",)
            if previous.words[0] == "boxes":
                return "new", 0, 1, -1
            return "edit", 0, 1

        report = evaluate([a, b], predict, parse)
        self.assertEqual(report["paired"], dict(count=1, both_exact=0, both_kind=1))
        self.assertEqual(report["kind_correct"], 2)
        self.assertEqual(report["whole_correct"], 0)
        matching = [b[0], dict(b[1], slot=0)]
        combined = evaluate([a, b, a, matching], predict, parse)
        self.assertEqual(combined["paired"], dict(count=2, both_exact=1, both_kind=2))
        self.assertEqual(combined["whole_correct"], 0)
        self.assertNotIn("paired", evaluate([a], predict, parse))
        self.assertNotIn("paired", evaluate([a, [b[0], start("take 3 6")]], predict, parse))

    def test_unsupported_new_turn_is_a_miss_and_clears_teacher_context(self):
        turns = [start("crates 11 17"), start(""), dict(text="pause", kind="pass")]
        histories = []

        def predict(text, previous):
            if text.words[0] == "pause":
                histories.append(previous)
                return ("pass",)
            return "new", 0, 1, -1

        report = evaluate([turns], predict, parse)
        self.assertEqual(report["unsupported"], 1)
        self.assertEqual(report["confusion"]["new"]["pass"], 1)
        self.assertEqual(report["missed"], 1)
        self.assertEqual(report["final_state_correct"], 0)
        self.assertEqual(histories, [None, parse("crates 11 17")])
