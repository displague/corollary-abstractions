"""ADR 0150 component tests."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class RoleLinks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(ROOT), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import links_capture
        cls.study = links_capture

    def predict(self, text, method, lookup=None):
        with patch.object(self.study.people_fit, "common", return_value=frozenset()):
            return self.study.decide(dict(text=text, source="flags", output="posts"), method,
                                     {}, lookup or {}, {"zorp", "din"})

    def test_two_direct_links_identify_a_reversal(self):
        lookup = {("glipped", "zorp"): ("v1>n1",), ("florned", "din"): ("v2>n2",)}
        tail = "when Bev arrived. the din has 8 flags and the zorp has 10 flags."
        a = "Vex glipped and Lem florned "+tail
        b = "Vex florned and Lem glipped "+tail
        first = self.predict(a, "wordnet", lookup)
        second = self.predict(b, "wordnet", lookup)
        self.assertEqual(first["owners"], ("lem", "vex"))
        self.assertEqual(second["owners"], ("vex", "lem"))
        self.assertEqual(first["evidence"][0]["evidence"], ("v2>n2",))
        self.assertEqual(first["evidence"][1]["evidence"], ("v1>n1",))
        self.assertNotEqual(first["representation"], second["representation"])
        self.assertEqual(self.predict(a, "position")["representation"],
                         self.predict(b, "position")["representation"])

    def test_ties_are_not_resolved_by_order_of_iteration(self):
        result = self.predict("Vex and Lem held 8 flags alongside 10 flags.", "position")
        self.assertEqual(result["reason"], "tied")
        self.assertFalse(result["owners"])

    def test_cannot_reuse_a_single_link_for_two_people(self):
        lookup = {("glipped", "zorp"): ("v1>n1",)}
        line = "Lem glipped by Bev and Vex. the zorp has 8 flags. a zorp has 10 flags."
        result = self.predict(line, "linked", lookup)
        self.assertFalse(result["owners"])
        self.assertEqual(result["reason"], "no_pair")

    def test_two_distinct_people_required_even_with_two_amounts(self):
        for arm in self.study.ARMS:
            result = self.predict("Lem has 8 flags. Lem has 12 flags.", arm)
            self.assertFalse(result["owners"])

    def test_score_seal_and_group_counts(self):
        import links_score
        data = self.study.pinned(ROOT/"results/links_capture.json", "acaf7854b8a394764244763816aca095ab23eded8c12d28dea32f05310834980")
        self.assertEqual(links_score.seal(data), links_score.DECISIONS)
        data["index_ms"] = 0
        self.assertEqual(links_score.seal(data), links_score.DECISIONS)
        rows = self.study.schedule()
        _, groups = links_score.labels(rows)
        self.assertEqual(len(groups), 24)
        results = links_score.run(ROOT/"results/links_capture.json")
        for arm in results["results"].values():
            s = arm["fresh"]
            self.assertEqual(s["right"]+s["wrong"]+s["unanswered"], 48)
            self.assertEqual(s["quiet"]+s["extra"], 8)
        data["fresh"]["ordered"].pop()
        self.assertNotEqual(links_score.seal(data), links_score.DECISIONS)
        with self.assertRaises(ValueError):
            links_score.labels(rows[:-1])

    def test_independent_replication_keys_and_controls(self):
        import links_validation
        results = links_validation.run(ROOT/"results")
        data = self.study.pinned(
            ROOT/"results/links_replication.json",
            "208c6534ade958bea94b706acdbc2fbbd33ef64ab8dbbf51510c7045494975e1",
        )
        keys = self.study.pinned(ROOT/"links_repeat_keys.json", links_validation.KEYS)
        typed = data["typed"]["fresh"]
        self.assertEqual([r["owners"] for r in typed["wordnet"]],
                         [r["owners"] for r in typed["prefix"]])
        errors = [(k, r) for k, r in zip(keys, typed["wordnet"], strict=True)
                  if k["owners"] and r["owners"] and k["owners"] != r["owners"]]
        self.assertEqual(len(errors), 8)
        for key, row in errors:
            self.assertEqual(set(row["owners"])-set(key["owners"]),
                             set(key["names"])-set(key["owners"]))
        for method in (*self.study.people_fit.ARMS, "position"):
            a, b = [results["replication"][m]["results"][method] for m in ("original", "typed")]
            self.assertEqual(a["fresh"], b["fresh"])
            self.assertEqual(a["earlier"], b["earlier"])
        for report in [results["opened"], *results["replication"].values()]:
            for arm in report["results"].values():
                self.assertEqual(len(arm["fresh"]["codes"]), 56)
                self.assertEqual(len(arm["earlier"]), 12)

    def test_unfiltered_repeat_can_reuse_an_unrelated_word(self):
        row = dict(text="Lem glipped by Bev and Vex. the zorp has 8 flags. a zorp has 10 flags.",
                   source="flags", output="posts")
        with patch.object(self.study.people_fit, "common", return_value=frozenset()):
            raw = self.study.decide(row, "linked", {}, {("glipped", "zorp"): ("v1>n1",)})
        self.assertIn("has", {p["word"] for p in raw["evidence"]})
