"""Differential tests for the serial fixture wall-clock diagnostic."""
import io
import sys
from pathlib import Path
from types import ModuleType
import unittest
from unittest.mock import patch

from experiments import fixture_profile as probe


class FixtureProfileTests(unittest.TestCase):
    def setUp(self):
        self.now = 0
        self.enterContext(patch.object(probe, "perf_counter_ns", lambda: self.now))
        # Running a nested suite must not drain the outer module's cleanups.
        self.enterContext(patch.object(unittest.case, "_module_cleanups", []))
        self.modules = {}

    def tick(self, cost):
        self.now += cost

    def module(self, case, name="fixture_a"):
        module = self.modules[name] = ModuleType(name)
        case.__module__ = name
        case.__qualname__ = "Case"
        module.Case = case
        return module

    def compare(self, *targets):
        with patch.dict(sys.modules, self.modules):
            def run(ordinary):
                self.now = 0
                return probe.measure(targets or list(self.modules), ordinary=ordinary,
                                     stream=io.StringIO())
            ordinary = run(True)
            profile = run(False)
        for key in ("successful", "tests", "started", "outcomes", "wall_ns"):
            self.assertEqual(ordinary[key], profile[key], key)
        self.assertEqual(profile["case_ns"] + profile["fixture_ns"]
                         + profile["unallocated_ns"], profile["wall_ns"])
        return profile

    def test_shared_cleanup_transitions_and_unallocated_time(self):
        tick = self.tick

        class First(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                tick(2)
                cls.addClassCleanup(tick, 11)

            @classmethod
            def tearDownClass(cls):
                tick(7)

            def run(self, result):
                tick(17)  # outside startTest/stopTest
                return super().run(result)

            def test_one(self):
                tick(3)
                self.addCleanup(tick, 5)

            test_two = test_one

        class Second(unittest.TestCase):
            def test_next(self):
                tick(23)

        def setup():
            tick(1)
            unittest.addModuleCleanup(tick, 19)

        module = self.module(First)
        module.setUpModule = setup
        module.tearDownModule = lambda: tick(13)
        self.module(Second, "fixture_b").setUpModule = lambda: tick(29)
        report = self.compare()
        self.assertTrue(report["successful"])
        self.assertEqual([(r["phase"], r["ns"]) for r in report["intervals"]], [
            ("setUpModule", 1), ("setUpClass", 2), ("case", 8), ("case", 8),
            ("tearDownClass", 18), ("tearDownModule", 32), ("setUpModule", 29),
            ("setUpClass", 0), ("case", 23), ("tearDownClass", 0), ("tearDownModule", 0),
        ])
        self.assertEqual(report["intervals"][5]["id"], "fixture_a")
        self.assertEqual(report["intervals"][6]["id"], "fixture_b")
        self.assertEqual(report["unallocated_ns"], 34)
        # A case-only control cannot distinguish the 82 shared ticks from overhead.
        self.assertEqual(report["wall_ns"] - report["case_ns"], 116)
        self.assertEqual(report["fixture_ns"], 82)

    def test_failed_or_skipped_setup_runs_cleanup_without_phantom_cases(self):
        tick = self.tick
        for level in ("Module", "Class"):
            for exc in (RuntimeError, unittest.SkipTest):
                with self.subTest(level=level, exc=exc):
                    class Case(unittest.TestCase):
                        def test_never_started(self):
                            self.fail()

                    def setup():
                        tick(5)
                        if level == "Class":
                            Case.addClassCleanup(tick, 7)
                        else:
                            unittest.addModuleCleanup(tick, 7)
                        raise exc("blocked")

                    module = self.module(Case)
                    if level == "Class":
                        Case.setUpClass = staticmethod(setup)
                    else:
                        module.setUpModule = setup
                    report = self.compare()
                    self.assertEqual(report["started"], [])
                    self.assertEqual(report["tests"], 0)
                    self.assertEqual(report["outcomes"][0][1:],
                                     ["error"] if exc == RuntimeError else ["skipped", "blocked"])
                    self.assertEqual(report["successful"], exc == unittest.SkipTest)
                    self.assertEqual(report["intervals"][0]["phase"], "setUp" + level)
                    self.assertEqual(report["fixture_ns"], 12)
                    self.assertFalse(any(i["phase"] == "tearDown" + level
                                         for i in report["intervals"]))

    def test_teardown_and_cleanup_errors_survive(self):
        def fail():
            self.tick(3)
            raise RuntimeError("failed teardown")

        class Case(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                cls.addClassCleanup(fail)
                unittest.addModuleCleanup(fail)

            tearDownClass = staticmethod(fail)

            def test_ok(self):
                pass

        self.module(Case).tearDownModule = fail
        report = self.compare()
        self.assertFalse(report["successful"])
        self.assertEqual([o[1] for o in report["outcomes"]], ["ok"] + ["error"] * 4)
        self.assertEqual(report["fixture_ns"], 12)

    def test_empty_discovery_and_decorated_skip_are_distinct(self):
        with patch.object(sys, "path", sys.path.copy()):
            empty = probe.measure([], discover=str(Path(__file__).resolve().parent),
                                  pattern="__no_matching_test_164__.py", stream=io.StringIO())
        self.assertEqual(empty["exit_code"], 5)
        self.assertFalse(empty["successful"])

        @unittest.skip("disabled")
        class Case(unittest.TestCase):
            @classmethod
            def setUpClass(cls):
                raise AssertionError("must not run")

            def test_one(self):
                self.fail()

        self.module(Case)
        report = self.compare()
        self.assertEqual(report["exit_code"], 0)
        self.assertEqual(report["outcomes"], [["fixture_a.Case.test_one", "skipped", "disabled"]])
        self.assertEqual([r["phase"] for r in report["intervals"]], ["case", "tearDownModule"])

    def test_repeated_ids_and_case_outcomes(self):
        class Case(unittest.TestCase):
            @unittest.expectedFailure
            def test_a(self):
                self.fail()

            @unittest.expectedFailure
            def test_b(self):
                pass

            def test_c(self):
                with self.subTest(k=1):
                    self.fail()

            @unittest.skip("absent")
            def test_d(self):
                pass

            def test_e(self):
                self.fail()

            def test_f(self):
                raise RuntimeError()

        self.module(Case)
        report = self.compare("fixture_a", "fixture_a")
        self.assertEqual(report["tests"], 12)
        self.assertEqual([o[1] for o in report["outcomes"]], 2 * [
            "expected failure", "unexpected success", "failure", "skipped", "failure", "error",
        ])
        self.assertIn("k=1", report["outcomes"][2][0])
