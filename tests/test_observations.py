"""Synthetic checks for the observation study. No model files or external archives."""
from copy import deepcopy
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def saved(name):
    return json.loads((ROOT/"results"/("observation_"+name+".json")).read_bytes())


class EvidenceTests(unittest.TestCase):
    def test_refusals_are_not_counted_as_correct_numbers(self):
        report = saved("grade")
        self.assertEqual(report["interventions"], 32)
        for tag in ("numeric", "shared", *report["split"]):
            row = report[tag] if tag in report else report["split"][tag]
            for mode in ("strict", "reviewed"):
                m = row[mode]
                self.assertEqual(m["right"]+m["wrong"]+m["unscored"], 22)
                self.assertEqual(m["right"]+m["wrong"]+len(m["unsupported"]), m["coverage"])
                self.assertTrue(set(m["explicit"]).isdisjoint(m["unsupported"]))
                self.assertTrue(set(m["confirmed_pairs"]) <= set(m["pairs"]))
        for mode in ("split", "removed"):
            for key in ("native", "typed"):
                a, b = report[mode]["linked"], report[mode][key]
                for field in ("reviewed", "strict", "evidence"):
                    self.assertEqual(a[field], b[field])

    def test_replay_retains_bad_public_outputs_and_checks_earlier_controls(self):
        reports = saved("replay")["public"]
        frozen = json.loads((ROOT/"results"/"typed_replay.json").read_bytes())["runs"]["words"]
        for row in reports.values():
            self.assertEqual(row["traces"], frozen["traces"])
            self.assertEqual(row["report"]["overall"]["candidate"]["outputs_sha256"],
                             frozen["report"]["overall"]["candidate"]["outputs_sha256"])
            self.assertEqual(row["controls"], reports["linked"]["controls"])
            self.assertFalse(row["changed_script_codes"])
            self.assertNotEqual(row["report"]["scripts"]["candidate"]["replies_sha256"],
                                frozen["report"]["scripts"]["candidate"]["replies_sha256"])

    def test_catalog_repetition_remains_visible_despite_same_script_grade(self):
        results = saved("ablation")
        before, after = (results[k]["scripts"]["catalog_subtraction"] for k in ("linked", "linked_edit"))
        self.assertEqual(before, ["51", "51"])
        self.assertEqual(before[0], after[0])
        self.assertNotIn(after[1], ("51", "18"))
        self.assertIn("not sure", after[1])
        self.assertEqual(results["overlap"]["third"]["proof"], saved("grade")["split"]["overlap"]["evidence"])


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import observation_ablation
            import observation_score
        cls.follow = observation_ablation
        cls.score = observation_score
        cls.study = cls.follow.study
        cls.fit = cls.study.fit

    def test_rebuild_lessons_and_ensure_no_answer_echo(self):
        for legacy in (False, True):
            rows = list(self.fit.lessons(legacy=legacy))
            receipt = saved("fit" if legacy else "corrected")
            self.assertEqual(sha256(json.dumps(rows).encode()).hexdigest(), receipt["examples"])
            self.assertEqual(len(rows), 8192)
            outside = 0
            for source, query, positive, label in rows:
                digits = self.score.grade.amounts(source)
                self.assertEqual(len(digits), 2)
                self.assertEqual(positive, int(label >= 0))
                for n in self.score.grade.amounts(query):
                    if not legacy:
                        self.assertEqual(n, digits[0])
                    outside += positive and n not in digits
            self.assertEqual(outside, 155 if legacy else 0)

    def test_token_features_ignore_magnitude_and_retain_identity(self):
        def inputs(source, query, linked=True):
            a, b = self.fit.tokens(source), self.fit.tokens(query)
            return self.fit.features(a+b, len(a), {}, {}, self.fit.links.python if linked else None)
        self.assertEqual(inputs("Kim packed 3 bags of 7", "Did Kim pack 3?"),
                         inputs("Jin faxed 32 bags of 18", "Did Jin fax 32?"))
        a = inputs("Kim packed 3 bags of 7", "Did Kim pack 3?")
        b = inputs("Kim packed 3 bags of 7", "Did Jin pack 3?")
        self.assertNotEqual(a, b)
        self.assertTrue(all(v[-1] == 0 for v in inputs("Jin has 1 and 2", "Jin?", False)[1]))

    def test_input_bounds_and_distances(self):
        history = ("Nia has 2 mugs and 3 cups.", "Unrelated.", "There are 7 tins of 8.", "Sorry?")
        rows = list(self.study.observations(history, "How many mugs?"))
        self.assertEqual([(r[0], r[3]) for r in rows], [(2, (7, 8)), (4, (2, 3))])
        for scene in ("2.5 and 7", "-1 and 3", "2 and 4 and 6", "2 and a dozen", "3/4", "2% of 8"):
            self.assertFalse(list(self.study.observations([scene], "How many?")))
        self.assertFalse(list(self.study.observations(history, "a "*94)))

    def test_program_choice_refuses_ties_or_invalid_logits(self):
        torch = self.fit.torch
        candidates = list(self.study.observations(["3 and 7"], "How many?"))
        for bad in ([0., 1.]+[0.]*6, [0., 0., 1.]+[0.]*5, [0., float("nan"), 1.]+[0.]*5):
            model = Mock(vocab={}, return_value=torch.tensor([bad]))
            self.assertIsNone(self.study.decide(Mock(models=(model,), align=None), candidates, ("how",)))
        model = Mock(vocab={}, return_value=torch.tensor([[0., 1., 2.]+[0.]*5]))
        choice = self.study.decide(Mock(models=(model,), align=None), candidates, ("how",))
        self.assertEqual(choice, (candidates[0], self.fit.PROGRAMS[0]))

    def test_speaker_boundary_and_exception_cleanup(self):
        trial = self.study.Trial(Mock())
        trial.recent = [(str(i), "No, use 88 and 99.") for i in range(5)]

        def inspect(_, text):
            self.assertEqual(trial.candidate.history, ("1", "2", "3", "4"))
            raise RuntimeError("probe")

        with patch.object(self.study.chat.typed.source.Trial, "reply", inspect):
            with self.assertRaisesRegex(RuntimeError, "probe"):
                trial.reply("Which?")
        self.assertEqual(trial.candidate.history, ())

    def test_question_echo_counterfactual_preserves_other_words(self):
        project = self.follow.project
        self.assertEqual(project("About 7 crates", (7, 19), hide=True), "About   crates")
        self.assertEqual(project("About 7 crates", (7, 19), hide=False), "About 7 crates")
        self.assertIsNone(project("About 17 crates", (7, 19), hide=True))
        self.assertIsNone(project("7 or 21", (7, 19), hide=False))

    def test_bad_gold_and_wrong_source_are_detected(self):
        data = self.score.trial.schedule()
        gold = self.score.old.pinned("observation_keys.json", self.score.KEY)
        self.score.labels(data, gold)
        for key, value in (("value", 0), ("source", True), ("source", -1), ("slots", [1, 1])):
            corrupt = deepcopy(gold)
            corrupt[0][key] = value
            with self.assertRaises(ValueError):
                self.score.labels(data, corrupt)
        trace = dict(source=data[0][0], distance=2, prior=True, total=43, kind="program",
                     op="add", slots=[0, 1])
        rows = [dict(replies=["43"], traces=[None, None, trace])]
        self.assertEqual(self.score.evidence(rows, data[:1], gold[:1])["nonadjacent"], [1])
        reverse = [dict(gold[0], slots=[1, 0])]
        self.assertEqual(self.score.evidence(rows, data[:1], reverse)["exact"], [1])
        trace.update(op="multiply", total=406)
        rows[0]["replies"] = ["406"]
        reverse[0].update(op="multiply", value=406)
        self.assertEqual(self.score.evidence(rows, data[:1], reverse)["exact"], [1])
        trace.update(op="subtract", total=-15)
        rows[0]["replies"] = ["-15"]
        reverse[0].update(op="subtract", value=15)
        self.assertEqual(self.score.evidence(rows, data[:1], reverse)["mismatch"], {"addresses": 1})
        trace["distance"] = 1
        with self.assertRaisesRegex(ValueError, "provenance"):
            self.score.evidence(rows, data[:1], gold[:1])
