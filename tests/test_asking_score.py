"""Independent scoring checks without model training or access to benchmark files."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def retained(name):
    return json.loads((ROOT/"results"/f"asking_{name}.json").read_bytes())


class TrialChecks(unittest.TestCase):
    def test_opened_and_replacement_denominators(self):
        original = retained("controls")
        new = retained("learned")
        self.assertEqual(original["source"], new["source"])
        for report in (original, new):
            for name, method in report["methods"].items():
                split = method["split"]
                self.assertEqual(sum(split[k] for k in ("correct", "wrong", "unscored")), 1000)
                self.assertEqual(sum(method["routes"]["early"].values()), split["first_numbers"])
                self.assertEqual(sum(method["routes"]["final"].values()), split["correct"]+split["wrong"])
                self.assertEqual(method["single"]["candidate"]["total"], 1750)
                self.assertEqual(sum(len(w["codes"]) for w in method["writers"].values()), 216)
                if name == "always":
                    self.assertEqual(split["answers"], report["source"])
        for k in ("writers", "scripts", "routes", "effect"):
            self.assertEqual(new["methods"]["ordered"][k], new["methods"]["typed"][k])

    def test_repeated_sessions_are_balanced(self):
        result = retained("measure")
        self.assertEqual(len(result["rounds"]), 6)
        self.assertEqual(len({tuple(v["order"]) for v in result["rounds"]}), 6)
        for row in result["rounds"]:
            self.assertEqual(set(row["order"]), {"always", "ordered", "typed"})
            self.assertTrue(all(row[k]["requests"] == 48 for k in row["order"]))
        self.assertTrue(0 <= result["retries"] < result["calls"])

    def test_every_visible_answer_is_counted(self):
        study = retained("grade")
        self.assertEqual(study["counts"], dict(supported=28, none=64, missing=4))
        for r in study["methods"].values():
            for mark in (r["strict"], r["reviewed"]):
                self.assertEqual(sum(mark[k] for k in ("right", "wrong", "unscored")), 28)
                self.assertEqual(len(mark["codes"]), 96)
                self.assertEqual(sum(mark[k] for k in ("right", "wrong", "unsafe", "unsolicited")),
                                 mark["coverage"])
            if "intent" in r:
                self.assertEqual(r["intent"]["right"]+len(r["intent"]["errors"]), 96)
            if "exact" in r:
                self.assertTrue(all(r["strict"]["codes"][i-1] == "+" for i in r["exact"]))
        self.assertEqual(dict(study["methods"]["ordered"], timing=None),
                         dict(study["methods"]["typed"], timing=None))


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import asking_score
        cls.score = asking_score
        cls.histories = asking_score.capture.histories()
        cls.keys = asking_score.old.pinned("asking_keys.json", asking_score.KEY)

    def test_reject_wrong_source_operation_and_answer(self):
        self.assertEqual(len(self.score.labels(self.histories, self.keys)), 96)
        for change in (dict(source=1), dict(slots=[1, 1]), dict(source=True), dict(value=-1),
                       dict(op="none"), dict(intent="missing")):
            keys = json.loads(json.dumps(self.keys))
            next(p[0] for p in keys if p[0]["value"] is not None).update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.score.labels(self.histories, keys)

    def test_a_quiet_chat_alone_is_never_a_complete_success(self):
        labels = self.score.labels(self.histories, self.keys)
        none = self.score.marks(labels, [None]*96)
        self.assertEqual(none["complete"], [])
        self.assertEqual(none["paired"], [])
        all_correct = self.score.marks(labels, [y["value"] for y in labels])
        self.assertEqual(len(all_correct["paired"]), 20)
        self.assertEqual(len(all_correct["complete"]), all_correct["testable"])
        for values in ([0]*96, [1]*96):
            wrong = self.score.marks(labels, values)
            self.assertEqual(wrong["unsafe"], 4)
            self.assertEqual(wrong["unsolicited"], 64)

    def test_distinct_decisions_can_be_lost_by_the_vocabulary(self):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import asking_diagnosis as diagnosis
        self.assertEqual(diagnosis.conflicts(["a", "a", "a", "b"], [False, True, True, True]),
                         dict(distinct=2, forced=1, conflicts=[[1, 2, 3]]))
        report = retained("diagnosis")
        self.assertEqual(report["loss"]["raw"]["all"]["forced"], 0)
        self.assertIn(16, report["loss"]["ordered"]["identical_pairs"])
        self.assertEqual(report["ordered"]["marks"], retained("grade")["methods"]["ordered"]["strict"])
        for method in ("ordered", "supplied"):
            ids = [i for group in report[method]["stages"].values() for i in group]
            self.assertEqual(sorted(ids), [i+1 for i, c in enumerate(report[method]["marks"]["codes"])
                                           if c in "+-?"])
