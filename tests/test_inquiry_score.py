"""Check the retained receipts, including weak and unscorable results."""
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


def saved(stem):
    return json.loads((ROOT/"results"/("inquiry_"+stem+".json")).read_bytes())


class EvidenceTests(unittest.TestCase):
    def test_all_arms_and_prompts_use_the_same_denominator(self):
        g = saved("grade")
        self.assertEqual(len(g["split"]), 21)
        self.assertEqual(g["split"].keys(), g["removed"].keys())
        for arm in (g["numeric"], g["shared"], *g["split"].values(), *g["removed"].values()):
            for method in ("strict", "reviewed"):
                m = arm[method]
                self.assertEqual(len(m["codes"]), 40)
                self.assertEqual(m["right"]+m["wrong"]+m["unscored"], 26)
                self.assertEqual(m["right"]+m["wrong"]+len(m["unsupported"]), m["coverage"])
                self.assertTrue(set(m["explicit"]).isdisjoint(m["unsupported"]))
                self.assertEqual(m["confirmed_pairs"], [
                    p for p in m["pairs"] if all(m["codes"][i-1] == "+" or i in m["explicit"]
                                                  for i in (2*p-1, 2*p))])
        for group in ("split", "removed"):
            for field in ("strict", "reviewed", "evidence"):
                self.assertEqual(g[group]["ordered"][field], g[group]["typed"][field])
        self.assertFalse(any(a["reviewed"]["coverage"] for a in g["removed"].values()))
        self.assertEqual(g["split"]["ordered"]["decisions"], g["split"]["typed"]["decisions"])
        self.assertEqual(g["panel_totals"]["ordered"]["calls"], 7*g["panel_totals"]["bag"]["calls"])

    def test_opened_analysis_separates_veto_from_arithmetic(self):
        details = saved("diagnostic")
        g = saved("grade")
        self.assertEqual(g["ordered"], details["ordered"])
        ids = details["ids"]
        self.assertEqual(ids["correct"], g["split"]["ordered"]["evidence"]["exact"])
        self.assertEqual(ids["unsupported number"], g["split"]["ordered"]["reviewed"]["unsupported"])
        self.assertEqual(sorted(ids["correct"]+ids["blocked +"]), g["split"]["overlap"]["evidence"]["exact"])
        self.assertEqual(set(ids["perfect arithmetic"]),
                         set(ids["correct"]+ids["wrong calculation"]+ids["no result"]))
        self.assertEqual(len(details["rows"]), 40)
        for row in details["rows"]:
            self.assertIn(row["id"], ids[row["stage"]])
            for arm, votes in row["votes"].items():
                step = g["split"][arm]["decisions"]["rows"][row["id"]-1]
                self.assertEqual((step["selected"], step["admitted"]), (row["selected"], sum(votes) >= 2))

    def test_parity_and_independent_checkpoints(self):
        parity, fit = saved("parity"), saved("fit")
        self.assertEqual(len(fit["weights"]), 15)
        self.assertEqual(len({r["sha256"] for r in fit["weights"].values()}), 15)
        self.assertEqual(parity["fits"].keys(), fit["conditions"].keys())
        for seed in (11, 23, 47):
            self.assertEqual(len({fit["weights"][f"{a}-{seed}"]["initial"] for a in parity["fits"]}), 1)
        for row in parity["fits"].values():
            self.assertTrue(0 < row["allowed"] < row["cases"])
            self.assertEqual(row["calls"], row["cases"]*6)
            self.assertTrue(0 <= row["retries"] < row["calls"])
            self.assertLessEqual(max(row["drift"]), 1e-4)
        paired = saved("sessions")
        self.assertEqual(paired["ordered"], saved("grade")["ordered"])
        self.assertEqual(len(paired["rounds"]), 6)
        self.assertGreater(paired["calls"], paired["retries"])

    def test_public_and_catalog_replies(self):
        result = saved("replay")
        old = json.loads((ROOT/"results"/"typed_replay.json").read_bytes())["runs"]["words"]
        for name, report in result["public"].items():
            self.assertEqual(report["traces"], old["traces"])
            for key in ("outputs_sha256", "wrong", "unscored", "correct", "total"):
                self.assertEqual(report["report"]["overall"]["candidate"][key],
                                 old["report"]["overall"]["candidate"][key])
            self.assertFalse(result["scripts"][name]["changed"])
        for name in ("earlier_linked", "sum"):
            change, = result["scripts"][name]["changed"]
            self.assertEqual((change["script"], change["turn"], change["current"]),
                             ("catalog_subtraction", 2, "51"))
            self.assertNotIn(change["frozen"], ("18", "51"))


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import inquiry_score
            import inquiry_parity
        cls.grade, cls.parity = inquiry_score, inquiry_parity

    def test_pins_and_attribution(self):
        g = self.grade
        lines = g.trial.histories()
        rows = g.labels(lines, g.old.pinned("inquiry_keys.json", g.KEY))
        self.assertEqual(len(g.old.pinned("inquiry_review.json", g.REVIEW)), saved("grade")["distinct"])
        for i, edit in [(0, dict(value=52)), (0, dict(source=True)), (16, dict(speaker=None)),
                        (21, dict(asked="Absent")), (2, dict(op="add")), (3, dict(slots=[1, 1]))]:
            with self.subTest(i=i), self.assertRaises(ValueError):
                g.labels(lines, rows[:i]+[dict(rows[i], **edit)]+rows[i+1:])

    def test_cut_visible_numbers_and_explicit_refusals(self):
        g = self.grade
        history = ["A", "B"]
        key = [{"value": 8}, {"value": None}]
        record = dict(input=g.capture.reference.digest(history), replies=["8", "8"], cuts=[True, True],
                      ns=3, turn_ns=[1, 2])
        refusal = dict(record, replies=["8", "Final: Unknown"])
        review = {g.old.code("8"): 8, g.old.code("Final: Unknown"): None}
        def score(a, b):
            return g.score("shared", [a, b], [history, history], key, review, reference=True)
        report = score(record, refusal)
        self.assertEqual(report["review_first"], [1, 2])
        self.assertEqual(report["review_other_first"], {})
        self.assertEqual(report["strict"]["right"], 0)
        self.assertEqual(report["reviewed"]["right"], 1)
        self.assertFalse(report["reviewed"]["confirmed_pairs"])
        clean = score(record, dict(refusal, cuts=[True, False]))
        self.assertEqual(clean["reviewed"]["confirmed_pairs"], [1])
        for edit in (dict(ns=True), dict(ns=float("nan")), dict(turn_ns=[True, 2]), dict(cuts=[0, 1])):
            with self.assertRaises(ValueError):
                score(dict(record, **edit), refusal)

    def test_adjacent_memory_is_still_a_prior_source(self):
        lines = ["I had 2 pears and bought 3 more.", "How many now?"]
        trace = dict(prior=True, source=lines[0], kind="program", slots=[0, 1], op="add", total=5)
        key = dict(focus=0, value=5, op="add", source=0, slots=[0, 1])
        row = dict(decisions=[None, None], replies=["", "5"], traces=[None, trace])
        step, = self.grade.decisions([row], [lines], [key], False)["rows"]
        self.assertTrue(step["prior_memory"])
        self.assertFalse(step["ranked_memory"] or step["other_number"])
        self.assertEqual(self.grade.evidence([row], [lines], [key])["exact"], [1])

    def test_an_always_retried_or_constant_majority_is_not_parity(self):
        p = self.parity
        cases = [(("x",), ("y",)), (("y",), ("x",))]
        with patch.object(p.native, "typed"), patch.object(p.native, "qualify") as native, \
                patch.object(p.native, "_reference") as reference, patch.object(p.native, "_round"):
            for retries, second in [(12, False), (0, True)]:
                native.return_value = Mock(calls=12, fallbacks=retries)
                reference.return_value = ([[True, True, False], [False, second, True]], 0)
                with self.assertRaises(ValueError):
                    p.check("ordered", (), cases, set(), None)
