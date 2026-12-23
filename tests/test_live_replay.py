import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from experiments.owner_replay import live, live_score as study


class ReplayTests(TestCase):
    def test_reference_sees_no_future_or_supplied_answers(self):
        seen = []

        def generate(batch):
            turns, = batch
            seen.append(list(turns))
            return [(str(len(turns)), False)]

        replies = live.dialogue(generate, ("a", "b", "c", "d"))
        self.assertEqual(replies, [(s, False) for s in "1357"])
        for i, turns in enumerate(seen):
            self.assertEqual([t["role"] for t in turns], ["user", "assistant"]*i + ["user"])
            self.assertEqual("".join(t["content"] for t in turns), "a1b3c5d"[:2*i+1])

    def test_number_measures_spoken_text_only(self):
        for s in ("18", "The limit is 18.", "For Ana, 18."):
            self.assertEqual(study.number(s, False), 18)
            self.assertIsNone(study.number(s, True))
        for s in ("-18", "I got 7 instead of 9.", "No.", ".18", "3.0", "1/2", "1,000", "k2"):
            self.assertIsNone(study.number(s, False))

    def test_reverse_order_changes_only_implicit_referents(self):
        base = dict(id=1, facts=["A has 4.", "B has 8."], a="Make it 12.", b="Maybe 12.")
        key = dict(id=1, edit="a", targets=[1, 0])
        labels = study.expected([base], [key])
        self.assertEqual([x["answer"] for x in labels], [4, 12, 4, 8, 12, 8, 4, 8])
        self.assertEqual(study.measure(study.controls(labels)["keep"], labels)["orders"], 0)
        values = [x["answer"] for x in labels]
        self.assertEqual(study.measure(values, labels)["stories"], 1)
        values[0] = None
        self.assertEqual(study.measure(values, labels)["orders"], 1)
        self.assertEqual(study.measure(values, labels)["other_silent"], 1)
        values[0] = 12
        self.assertEqual(study.measure(values, labels)["other_wrong"], 1)
        with self.assertRaises(ValueError):
            study.measure(values[:-1], labels)

    def test_anonymize_without_opening_key_or_exposing_source(self):
        records = {m: [dict(replies=[("First.", False)]*3+[(m, False)])] for m in ("plain", "reserve")}
        with (TemporaryDirectory() as tmp, patch.object(study, "read_runs", return_value=(records, {})),
              patch.object(live, "schedule", return_value=[("a", "b", "c", "d")]),
              patch.object(live, "read", side_effect=AssertionError("key"))):
            path = Path(tmp)/"ratings"
            result = study.evaluate(None, anonymized=path)
            self.assertEqual(result["count"], 2)
            for row in path.read_text(encoding="utf8").splitlines():
                self.assertEqual(set(json.loads(row)), {"id", "lines", "spoken", "cut"})

    def test_registered_roster_and_controls(self):
        rows = live.read("live_blind.json", live.INPUTS)
        labels = study.expected(rows, live.read("live_keys.json", study.KEYS))
        schedule = list(live.schedule())
        self.assertEqual(len(schedule), 128)
        self.assertEqual(len(set(schedule)), 128)
        for i, row in enumerate(rows):
            a, b = row["facts"]
            for j in range(8):
                first, second, branch, q = schedule[8*i+j]
                self.assertEqual((first, second), (a, b) if j < 4 else (b, a))
                self.assertEqual(branch, row["a" if j % 4 < 2 else "b"])
                self.assertEqual(q, row["questions"][j%2])
        for name, baseline in study.controls(labels).items():
            result = study.measure(baseline, labels)
            self.assertEqual(result["stories"], 0)
            self.assertEqual(result["right"], {"keep": 96, "last": 80, "mention": 32}[name])

    def test_opened_reports_retain_the_paired_answers(self):
        folder = Path(live.__file__).resolve().parents[1]/"results"
        result = json.loads((folder/"live_corrections.json").read_bytes())
        probe = json.loads((folder/"live_support.json").read_bytes())
        ratings = live.read("live_readings.json", study.READINGS)
        self.assertEqual((result["inputs"], result["keys"], result["review"]),
                         (live.INPUTS, study.KEYS, study.READINGS))
        for name, row in result["methods"].items():
            self.assertEqual(len(row["primary"]["total"]["codes"]), 128)
            self.assertEqual(row["timing"]["requests"], 128)
            for diff in row["interpretation_diffs"]:
                self.assertEqual(diff["reading"], ratings["numbers"][diff["entry"]])
                self.assertEqual(diff["strict"], study.number(diff["spoken"], False))
        arm = result["methods"]["augmented"]
        self.assertEqual(arm["transcripts"], probe["methods"]["unchanged"]["transcripts"])
        self.assertEqual(arm["primary"], probe["methods"]["unchanged"]["live"])
        self.assertEqual(sum(probe["transitions"].values()), 128)
        previous = json.loads((folder/"compact_chat.json").read_bytes())["methods"]["augmented"]
        for key in ("detour", "assent"):
            self.assertEqual(previous[key]["digest"], probe["methods"]["unchanged"][key]["digest"])
