"""Prediction: a higher turn score cannot compensate for losing a whole dialogue."""

from dataclasses import replace
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from reader_registry import Evidence, Limits, Registry


class Reader:
    def __init__(self, tag):
        self.tag = tag

    def classify(self, request):
        return self.tag, request


class ReplacementTests(unittest.TestCase):
    def setUp(self):
        self.registry = Registry()
        self.first = Mock(side_effect=lambda: Reader("v1"))
        self.second = Mock(side_effect=lambda: Reader("v2"))
        self.registry.register("role", 1, "old", self.first)
        self.registry.register("role", 1, "new", self.second)
        self.old = Evidence("role", 1, "old", 500, 2.0, {
            "A1": "correct", "B1": "miss", "X": "safe", "A": "complete",
            "B": "partial", "smoke": "retained",
        })
        self.new = replace(self.old, name="new", cases=dict(self.old.cases, B1="correct"))
        self.limits = Limits(600, 3.0)

    def reject(self, candidate, *, old=None, limits=None):
        result = self.registry.replace("role", old or self.old, candidate, limits or self.limits)
        self.assertFalse(result.accepted)
        self.assertTrue(result.reasons)
        self.assertEqual(self.registry.active("role"), "old")
        return result.reasons

    def test_registration_never_silently_replaces(self):
        for args in (("role", 2, "old", self.second), ("", 1, "name", Reader),
                     ("role", True, "name", Reader), ("role", 1, " ", Reader),
                     ("role", 1, "broken", None)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.registry.register(*args)
        self.assertIsNone(self.registry.active("missing"))
        self.assertIsNone(self.registry.bind("missing", 1))
        self.assertIsNone(self.registry.bind("role", 2))
        self.assertIsNone(self.registry.bind("role", True))
        self.assertIsNone(self.registry.bind("role", 1, name="missing"))
        self.assertEqual(self.registry.bind("role", 1, name="new").name, "new")
        self.assertEqual(self.registry.active("role"), "old")
        self.first.assert_not_called()
        self.second.assert_not_called()

    def test_same_totals_with_different_failures_are_not_a_speed_win(self):
        swapped = dict(self.old.cases, A1="miss", B1="correct")
        self.reject(replace(self.new, cases=swapped, p95_ms=1.0))
        self.first.assert_not_called()
        self.second.assert_not_called()

    def test_promotion_and_rollback_leave_bound_sessions_unchanged(self):
        self.registry.register("other", 1, "old", Reader)
        old = self.registry.bind("role", 1)
        self.assertTrue(self.registry.replace("role", self.old, self.new, self.limits).accepted)
        self.assertEqual(self.registry.active("other"), "old")
        self.first.assert_not_called()
        self.assertEqual(old.load().classify(7), ("v1", 7))
        self.assertIs(old.load(), old.load())
        self.first.assert_called_once()
        new = self.registry.bind("role", 1)
        self.assertFalse(self.registry.replace("role", self.old, self.new, self.limits).accepted)
        self.assertTrue(self.registry.rollback("role"))
        self.assertEqual(new.load().classify(8), ("v2", 8))
        self.assertEqual(self.registry.bind("role", 1).name, "old")
        self.assertFalse(self.registry.rollback("role"))

    def test_incompatible_evidence_cannot_trigger_loading(self):
        self.registry.register("role", 2, "v2", self.second)
        for fields in (dict(version=2, name="v2"), dict(version=2), dict(name="missing"),
                       dict(capability="other"), dict(name="old")):
            self.reject(replace(self.new, **fields))
        self.reject(None)
        self.second.assert_not_called()

    def test_broken_candidate_and_wrong_callable_shape(self):
        class Broken:
            def classify(self, request, extra):
                return extra

        self.second.side_effect = FileNotFoundError("missing checkpoint")
        self.reject(self.new)
        binding = self.registry.bind("role", 1, name="new")
        self.assertIsNone(binding.load())
        self.assertIsNone(binding.load())
        self.assertEqual(self.second.call_count, 2)
        self.second.side_effect = Broken
        self.reject(self.new)
        self.second.side_effect = object
        self.reject(self.new)

    def test_fail_closed_on_empty_unpaired_or_relabelled_cases(self):
        for cases in ({}, {"A": "correct"}, dict(self.new.cases, Y="safe"),
                      dict(self.new.cases, A1="safe"), dict(self.new.cases, X="ok")):
            self.reject(replace(self.new, cases=cases))
        for missing in ("X", "smoke"):
            cases = dict(self.new.cases)
            del cases[missing]
            self.reject(replace(self.new, cases=cases), old=replace(self.old, cases=cases))

    def test_regressions_and_cost_overruns_survive_aggregate_gain(self):
        candidate = replace(self.new, cases=dict(self.new.cases, A="partial", X="false",
                                                  smoke="lost"), parameters=601, p95_ms=3.1)
        self.assertEqual(set(self.reject(candidate)), {
            "parameter budget exceeded", "latency budget exceeded", "protected check failed",
            "more unsupported answers", "fewer complete dialogues",
        })
        for status in ("miss", "wrong"):
            cases = dict(self.old.cases, A1=status)
            self.reject(replace(self.new, cases=cases, parameters=1))
        self.second.assert_not_called()

    def test_costs_must_be_measured_and_efficiency_gain_must_be_real(self):
        for n in (True, -1, 12.1, None):
            self.reject(replace(self.new, parameters=n))
        for t in (0, -1, math.inf, math.nan, None, True):
            self.reject(replace(self.new, p95_ms=t))
            self.reject(self.new, old=replace(self.old, p95_ms=t))
            self.reject(self.new, limits=Limits(600, t))
            self.reject(self.new, limits=Limits(600, 3, t))
        same = replace(self.old, name="new")
        self.reject(same)
        self.reject(replace(same, p95_ms=1.81))
        for efficient in (replace(same, p95_ms=1.8), replace(same, parameters=499)):
            self.assertTrue(self.registry.replace("role", self.old, efficient, self.limits).accepted)
            self.assertTrue(self.registry.rollback("role"))
