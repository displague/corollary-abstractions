"""Small controls for the opt-in WRITE worker. No real staging here."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from experiments import write_batch as batch
from experiments import write_module_shadow as shadow
from tests.test_writer_profile import corpus


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parser = batch.WorkerParser()

    def check(self):
        got = self.parser.load(self.root)
        expected = batch.profile.matcher.load_nodes(self.root)
        self.assertEqual(got, expected)
        for_report = batch.profile.matcher.build_report
        self.assertEqual(for_report(*got), for_report(*expected))
        return got

    def test_edit_despite_same_path_length_and_time_then_drop_and_recreate(self):
        path = corpus(self.root, "a", "P = Q")
        stamp = path.stat()
        self.check()
        corpus(self.root, "a", "P = P")
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertEqual(path.stat().st_size, stamp.st_size)
        self.check()
        path.unlink()
        self.check()
        corpus(self.root, "a", "P = P")
        self.check()
        path.parent.rename(self.root/"b")
        nodes, _ = self.check()
        self.assertEqual(nodes[0].discipline, "b")
        self.assertEqual(self.parser.calls, {"parsed": 4})

    def test_caller_cannot_poison_or_carry_forward_answers(self):
        corpus(self.root, "a", "P = Q")
        corpus(self.root, "b", "")
        nodes, problems = self.check()
        nodes[0].missing_slots.append("poison")
        problems.clear()
        self.check()
        self.assertEqual(self.parser.calls, {"parsed": 2, "reused": 2})
        self.parser = batch.WorkerParser()
        self.check()
        self.assertEqual(self.parser.calls, {"parsed": 2})

    def test_malformed_input_does_not_return_earlier_result(self):
        path = corpus(self.root, "a", "P = Q")
        self.check()
        path.write_text("{", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.parser.load(self.root)

    def test_same_files_under_changed_aliases_require_a_new_parse(self):
        matcher = batch.profile.matcher
        corpus(self.root, "early", "BEFORE(P, Q) = R")
        corpus(self.root, "late", "LT(P, Q) = R")
        guarded = batch.SettingsWorker()
        original = self.check()
        self.assertEqual(guarded.load(self.root), original)
        def groups(pair):
            return matcher.build_report(*pair)["group_counts"]["aliased"]
        self.assertEqual(groups(original), 1)
        with patch.dict(matcher.HEAD_ALIASES, {"BEFORE": "ordered_compose"}):
            fresh = matcher.load_nodes(self.root)
            self.assertEqual(groups(fresh), 0)
            self.assertEqual(groups(self.parser.load(self.root)), 1)
            self.assertEqual(self.parser.calls, {"parsed": 2, "reused": 2})
            self.assertEqual(guarded.load(self.root), fresh)
            self.assertEqual(guarded.load(self.root), fresh)
        self.assertEqual(guarded.load(self.root), original)
        self.assertEqual(guarded.calls, {"parsed": 6, "reused": 2})

    def test_mutable_settings_are_copied_and_a_budget_change_also_invalidates(self):
        matcher = batch.profile.matcher
        corpus(self.root, "case", "P = Q")
        self.parser = batch.SettingsWorker()
        self.check()
        self.check()
        with patch.object(matcher, "SYMMETRIC_RELATIONS", set(matcher.SYMMETRIC_RELATIONS)):
            matcher.SYMMETRIC_RELATIONS.clear()
            self.check()
        self.check()
        with patch.object(matcher, "SHAPE_ARRANGEMENT_BUDGET", 1):
            self.check()
        self.check()
        self.assertEqual(self.parser.calls, {"parsed": 5, "reused": 1})

    @unittest.skipUnless(hasattr(sys, "set_int_max_str_digits"), "No integer digit limit")
    def test_lower_integer_limit_refuses_a_warm_template_and_restores_cold(self):
        limit = sys.int_info.str_digits_check_threshold
        corpus(self.root, "number", "9" * (limit + 60) + " = Q")
        original = sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(limit + 100)
            old = batch.SettingsWorker()
            self.parser = batch.GuardedWorker()
            warm = self.check()
            self.assertEqual(old.load(self.root), warm)
            self.assertEqual(len(warm[0]), 1)
            sys.set_int_max_str_digits(limit)
            self.assertEqual(old.load(self.root), warm)
            with self.assertRaises(ValueError) as fresh:
                batch.profile.matcher.load_nodes(self.root)
            with self.assertRaises(ValueError) as guarded:
                self.parser.load(self.root)
            self.assertEqual(str(guarded.exception), str(fresh.exception))
            sys.set_int_max_str_digits(limit + 100)
            self.assertEqual(self.check(), warm)
            self.assertEqual(self.check(), warm)
        finally:
            sys.set_int_max_str_digits(original)
        self.assertEqual(self.parser.calls, {"parsed": 2, "reused": 1, "fallback_loads": 1})

    def test_recursion_limit_change_bypasses_the_table_until_restored(self):
        corpus(self.root, "case", "P = Q")
        self.parser = batch.GuardedWorker()
        self.check()
        original = sys.getrecursionlimit()
        try:
            sys.setrecursionlimit(original + 1)
            self.check()
            self.check()
        finally:
            sys.setrecursionlimit(original)
        self.check()
        self.assertEqual(self.parser.calls, {"parsed": 2, "fallback_loads": 2})

    def test_class_and_method_replacements_use_the_current_parser(self):
        matcher = batch.profile.matcher
        corpus(self.root, "case", "P = Q")
        self.parser = batch.GuardedWorker()
        original = self.check()

        class RefusingParser(matcher.Parser):
            def parse(self):
                raise matcher.TemplateParseError("different parser")

        for change in (patch.object(matcher, "Parser", RefusingParser),
                       patch.object(matcher.Parser, "parse", RefusingParser.parse)):
            with change:
                nodes, problems = self.check()
                self.assertEqual(nodes, [])
                self.assertIn("different parser", problems[0])
            self.assertEqual(self.check(), original)
        self.assertEqual(self.parser.calls, {"parsed": 3, "fallback_loads": 2})

    def test_default_parameter_replacement_can_change_the_same_method(self):
        matcher = batch.profile.matcher
        corpus(self.root, "bar", "F(P|Q) = R")
        self.parser = batch.GuardedWorker()
        before = self.check()
        with patch.object(matcher.Parser.parse_args, "__defaults__", (True,)):
            self.assertNotEqual(self.check(), before)
        self.assertEqual(self.check(), before)
        self.assertEqual(self.parser.calls, {"parsed": 2, "fallback_loads": 1})

    def test_guarded_worker_keeps_alias_invalidation(self):
        matcher = batch.profile.matcher
        corpus(self.root, "early", "BEFORE(P, Q) = R")
        self.parser = batch.GuardedWorker()
        original = self.check()
        with patch.dict(matcher.HEAD_ALIASES, {"BEFORE": "ordered_compose"}):
            self.assertNotEqual(self.check(), original)
        self.assertEqual(self.check(), original)
        self.assertEqual(self.parser.calls, {"parsed": 3})

    def run_case(self, hooks, name, action):
        case = unittest.FunctionTestCase(action)
        case.id = lambda: name
        case.run(hooks)
        self.assertTrue(hooks.wasSuccessful(), (hooks.errors, hooks.failures))

    def replay(self):
        corpus(self.root, "early", "BEFORE(P, Q) = R")
        hooks = shadow.SettingsHooks(batch)
        writer = batch.profile.writer
        with patch.object(writer, "match_signatures", hooks), \
                patch.object(writer, "_measure_matcher_delta", hooks.measure_delta):
            self.run_case(hooks, "early refusal", lambda: None)
            self.run_case(hooks, shadow.STANDALONE, lambda: writer._matcher_summary(self.root))
            self.run_case(hooks, "comparison",
                          lambda: writer._measure_matcher_delta(self.root, self.root, "early"))
        return hooks

    def test_settings_trace_accepts_a_direct_summary_and_a_complete_delta(self):
        hooks = self.replay()
        hooks.verify()
        self.assertEqual((hooks.loads, hooks.reports, hooks.deltas), (3, 3, 1))
        self.assertEqual(hooks.trace["early refusal"], [])
        self.assertEqual(hooks.trace[shadow.STANDALONE], ["load", "report"])
        self.assertEqual(hooks.parser.calls, {"parsed": 1, "reused": 2})
        for key, value in (("reused", 0), ("fallback_loads", 1)):
            calls = hooks.parser.calls.copy()
            calls[key] = value
            with patch.object(hooks.parser, "calls", calls), self.assertRaises(ValueError):
                hooks.verify()

    def test_replay_rejects_balanced_totals_across_tests(self):
        hooks = self.replay()
        hooks.trace["early refusal"].append(hooks.trace["comparison"].pop(2))
        with self.assertRaisesRegex(ValueError, "Unexpected matcher sequence"):
            hooks.verify()
        hooks = self.replay()
        hooks.trace["early refusal"], hooks.trace[shadow.STANDALONE] = ["load", "report"], []
        with self.assertRaises(ValueError):
            hooks.verify()

    def test_replay_rejects_copied_nodes_or_problems_despite_matching_values(self):
        for copy_nodes in (True, False):
            hooks = self.replay()

            def comparison():
                for _ in range(2):
                    nodes, problems = hooks.load_nodes(self.root)
                    if copy_nodes:
                        nodes = list(nodes)
                    else:
                        problems = list(problems)
                    hooks.build_report(nodes, problems)

            with patch.object(hooks, "delta", comparison):
                self.run_case(hooks, "copy", hooks.measure_delta)
            self.assertEqual(hooks.trace["copy"].count("wrong report inputs"), 2)
            with self.assertRaises(ValueError):
                hooks.verify()

    def test_trace_retains_a_failed_load_even_if_the_caller_catches_it(self):
        hooks = self.replay()
        (self.root/"early"/"nodes.json").write_text("{", encoding="utf-8")

        def caught():
            with self.assertRaises(json.JSONDecodeError):
                hooks.load_nodes(self.root)

        self.run_case(hooks, "caught", caught)
        self.assertEqual(hooks.trace["caught"], ["load failed"])
        with self.assertRaisesRegex(ValueError, "Unexpected matcher sequence"):
            hooks.verify()

    def test_failed_assumption_keeps_timing_digest_and_nonzero_exit(self):
        hooks = self.replay()
        hooks.trace[shadow.STANDALONE] = []
        metrics = dict(tip=shadow.SETTINGS_TIP, tests=3, sha256=shadow.EXPECTED,
                       seconds=1.25, trace=hooks.trace)
        out = StringIO()
        with patch.object(shadow, "check"), redirect_stdout(out), \
                self.assertRaisesRegex(ValueError, "Unexpected matcher sequence"):
            shadow.finish(self.root, hooks, metrics, settings=True)
        self.assertEqual(json.loads(out.getvalue()), dict(metrics, verdict="failed"))

    def test_one_changed_report_or_receipt_aborts_the_comparison(self):
        first = {"evidence": {"reports": ["one", "two"], "receipts": ["accepted"]}, "suite_s": 2}
        other = deepcopy(first)
        other["suite_s"] = 1
        self.assertEqual(batch.compare(first, other)["shared"], {"suite_s": 1})
        for field in first["evidence"]:
            other = deepcopy(first)
            other["evidence"][field][0] = "different"
            with self.assertRaises(ValueError):
                batch.compare(first, other)
