"""Independent checker tests use the handwritten key and no evaluator."""

from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

with patch.object(sys, "path", [str(Path(__file__).resolve().parents[1]), *sys.path]):
    from experiments.possibilities import checker
    from experiments.possibilities.controls import LABELS, ROOT, SOURCE, load


class CheckerTests(unittest.TestCase):
    def setUp(self):
        self.roster = load(ROOT / "sources.json", SOURCE)
        labels = load(ROOT / "labels.json", LABELS)
        self.masks = labels["masks"]
        texts = {s["id"]: s["text"] for s in self.roster["sources"]}
        groups = {s["id"]: s["sources"] for s in self.roster["cases"]}
        self.records = []
        for case, view, active, held, bits, *results in labels["views"]:
            for query, (status, answer, witnesses) in zip(("red", "blue"), results, strict=True):
                self.records.append(dict(
                    case=case, view=view, query=query, format="possibility_record/1",
                    manifest_sha256=SOURCE, sources=list(groups[case]),
                    spans=[texts[name] for name in groups[case]], bits=bits, status=status,
                    accepted=list(active), deferred=deepcopy(held), answer=answer,
                    witnesses=witnesses))

    def reject(self, stage):
        with self.assertRaises(checker.Rejected) as caught:
            checker.verify(self.roster, self.masks, self.records)
        self.assertEqual(caught.exception.stage, stage)

    def test_full_population_replays_without_mutation(self):
        self.assertEqual(len(self.records), 64)
        inputs = self.roster, self.masks, self.records
        before = deepcopy(inputs)
        self.assertIsNone(checker.verify(*inputs))
        self.assertEqual(inputs, before)
        self.records.reverse()
        self.reject("order")

    def test_frozen_roster_includes_questions_negatives_and_order(self):
        for field in ("sources", "queries", "negatives", "cases", "assignments", "views"):
            with self.subTest(field=field):
                self.roster[field].reverse()
                self.reject("id" if field == "sources" else "roster")
                self.roster[field].reverse()
        self.roster["cases"][0]["sources"] = ("r",)
        self.reject("roster")

    def test_readings_precede_source_mask_and_record_checks(self):
        self.records.clear()
        self.masks["dr"] = "1111"  # never active, so no intersection would detect this
        self.reject("mask")
        source = self.roster["sources"][0]
        for field, value in (("text", ""), ("formula", ["full", "blue"]),
                             ("polarity", "negative"), ("force", "doubt"), ("speaker", "Jo")):
            source[field] = value
            self.reject(field)

    def test_unknown_or_missing_masks(self):
        self.masks["n01"] = "0000"
        self.reject("mask")
        del self.masks["n01"], self.masks["jr"]
        self.reject("mask")

    def test_sources_only_gate_checks_every_bit_before_intersection(self):
        with patch.object(checker, "_expected", side_effect=AssertionError):
            self.assertIsNone(checker.verify_sources(self.roster, self.masks))
            for name, mask in self.masks.items():
                for i in range(4):
                    edited = mask[:i] + str(1 - int(mask[i])) + mask[i+1:]
                    with self.subTest(name=name, bit=i), self.assertRaises(checker.Rejected) as caught:
                        checker.verify_sources(self.roster, {**self.masks, name: edited})
                    self.assertEqual(caught.exception.stage, "mask")
            for field in ("force", "speaker"):
                self.roster["sources"][-1][field] = None
                with self.assertRaises(checker.Rejected) as caught:
                    checker.verify_sources(self.roster, self.masks)
                self.assertEqual(caught.exception.stage, field)

    def test_changed_freeze_is_distinct_from_submitted_reading(self):
        with patch.object(checker, "load", side_effect=ValueError("changed")):
            self.reject("freeze")

    def test_coverage_and_unhashable_keys(self):
        saved = self.records.pop()
        self.reject("missing")
        self.records.append(dict(self.records[0]))
        self.reject("duplicate")
        self.records[-1] = dict(saved, case="n01")
        self.reject("extra")
        self.records[-1]["view"] = []
        self.reject("schema")
        self.records[-1] = dict(saved, receipt=True)
        self.reject("schema")
        del self.records[-1]["receipt"], self.records[-1]["answer"]
        self.reject("schema")

    def test_exact_types_and_provenance_including_deferred_spans(self):
        for i, field, value, stage in (
            (0, "answer", 1, "conclusion"), (4, "answer", 0.0, "conclusion"),
            (1, "status", "inconsistent", "conclusion"), (0, "bits", 11, "bits"),
            (0, "manifest_sha256", LABELS, "provenance"), (0, "format", "", "provenance"),
            (12, "spans", [], "provenance"), (12, "sources", ["jr", "dr"], "provenance"),
            (12, "deferred", [["dr", "report"], ["jr", "report"]], "partition"),
            (0, "accepted", ("r",), "partition"), (0, "witnesses", ["10"], "witness"),
            (17, "witnesses", ["01", "10"], "witness"), (25, "witnesses", None, "witness"),
        ):
            with self.subTest(i=i, field=field, value=value):
                row = self.records[i]
                old, row[field] = row[field], value
                self.reject(stage)
                row[field] = old

    def test_view_semantics_precede_replay_and_later_checks(self):
        self.records[0]["witnesses"] = []
        self.records[12]["view"], self.records[14]["view"] = "assumed", "endorsed"
        self.reject("partition")

    def test_intersection_answer_and_witness_do_not_blindly_trust_the_key(self):
        for index, value in ((4, "0111"), (5, ["forced", 1, ["10", "11"]]),
                             (6, ["open", None, ["11", "10"]])):
            labels = load(ROOT / "labels.json", LABELS)
            labels["views"][0][index] = value
            with self.subTest(index=index), patch.object(
                    checker, "load", side_effect=[deepcopy(self.roster), labels]):
                self.reject("freeze")


if __name__ == "__main__":
    unittest.main()
