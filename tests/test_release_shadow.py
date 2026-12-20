"""Portable controls. The raw release transcripts stay out of Git."""

from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))

import release_shadow as s  # noqa: E402
import release_shadow_replay as replay  # noqa: E402


class ImpactTests(unittest.TestCase):
    def setUp(self):
        # These are simulated fingerprints, no inference about actual caches.
        self.ctx = {k: sha256(k.encode()).hexdigest() for k in s.CONTEXT}
        self.ctx["clean_tree"] = True

    def test_known_changes_select_a_first_check(self):
        for path, kind, targets in [
            ("docs/NATURAL-QUESTIONS.md", "docs", replay.ORDERED),
            ("experiments/natural_language.py", "reader", replay.BOTH),
            ("experiments/results/scale_reader_v2.pt", "weights", replay.BOTH),
        ]:
            with self.subTest(kind=kind):
                self.assertEqual(s.first_check([path], self.ctx, self.ctx), kind)
                self.assertEqual(s.candidate_targets([path], self.ctx, self.ctx), targets)

    def test_planted_path_invalidations_expand_to_full(self):
        paths = [
            "scripts/seed_physics.py", "scripts/match_signatures.py",
            "tests/test_gloss.py", "prover/lean/Example.lean", "scripts/write_stage.py",
            "schema/node.json", "data/physics/nodes.json", "scripts/validate_nodes.py",
            "experiments/release_shadow.py", "experiments/scale_questions.json",
            "experiments/results/unclassified.pt", "docs/new.md", "unknown",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertIsNone(s.candidate_targets([path], self.ctx, self.ctx))
                self.assertIsNone(s.candidate_targets(["README.md", path], self.ctx, self.ctx))

    def test_each_context_input_can_invalidate_an_otherwise_focused_edit(self):
        self.assertEqual(s.CONTEXT, {
            "history", "archive", "runtime", "packages", "environment", "config",
            "declared_inputs", "platform", "clean_tree",
        })
        for key in s.CONTEXT:
            with self.subTest(key=key):
                changed = dict(self.ctx)
                changed[key] = False if key == "clean_tree" else "0" * 64
                missing = {k: v for k, v in self.ctx.items() if k != key}
                for state in (changed, missing, {**self.ctx, key: None}):
                    self.assertIsNone(s.candidate_targets(["README.md"], self.ctx, state))
                    self.assertIsNone(s.candidate_targets(["README.md"], state, self.ctx))
                self.assertIsNone(s.candidate_targets(["README.md"], missing, missing))

    def test_empty_mixed_dirty_unknown_and_malformed_inputs(self):
        dirty = dict(self.ctx, clean_tree=False)
        added = dict(self.ctx, new_dependency="0" * 64)
        for state in (dirty, added, None, {}, dict(self.ctx, archive="bad")):
            self.assertEqual(s.first_check(["README.md"], state, state), "full")
        for changes in (None, [], ["README.md", "experiments/scale_chat.py"],
                        [None], ["docs/../README.md"], "README.md"):
            self.assertEqual(s.first_check(changes, self.ctx, self.ctx), "full")


class AccountingTests(unittest.TestCase):
    def test_multiline_status_setup_error_and_subtest_skips(self):
        text = (
            "setUpClass (test_one.Fixture) ... ERROR\n"
            "test_a (test_one.C.test_a)\nmultiline description ... FAIL\n"
            "test_b (test_one.C.test_b) ... \n"
            "  test_b (test_one.C.test_b) (i=1) ... skipped 'one'\n"
            "  test_b (test_one.C.test_b) (i=2) ... skipped 'two'\n"
            "Ran 2 tests in 1.23s\n"
        )
        rows, errors, seconds = s.parse_stream(text.replace("\n", "\r\n"))
        self.assertEqual((len(rows), errors, seconds), (2, 1, 1.23))
        self.assertEqual(rows["test_one.C.test_a"], "FAIL")
        report = s.compare_history({}, rows, errors)
        self.assertEqual(report["skip_events"], 2)
        self.assertEqual(report["statuses"]["skipped"], 1)

    def test_duplicate_ambiguous_or_missing_verdict_and_count_mismatch(self):
        line = "test_a (test_one.C.test_a) ... ok\n"
        footer = "Ran 2 tests in 1s\n"
        for text in (line, line + footer, line * 2 + footer, line + "ok\n" + footer,
                     line.replace("ok", "") + footer):
            with self.assertRaises(ValueError):
                s.parse_stream(text)

    def test_omission_reordering_skip_and_status_drifts_never_agree(self):
        rows = {"test_a.C.test_x": "ok", "test_a.C.test_y": "skipped 'one'"}
        targets = ("test_a",)
        s.require_match(rows, targets, rows)
        for replayed in ({}, dict(reversed(rows.items())), dict(rows, extra="ok"),
                         {**rows, "test_a.C.test_x": "ERROR"},
                         {**rows, "test_a.C.test_y": "skipped 'two'"},
                         {**rows, "test_a.C.test_y": "ok"}):
            with self.assertRaises(ValueError):
                s.require_match(rows, targets, replayed)
        with self.assertRaises(ValueError):
            s.require_match(rows, ("test_a", "test_missing"), rows)

    def test_full_comparison_catches_a_planted_omitted_failure(self):
        baseline = {"test_a.C.test_x": "ok", "test_b.C.test_y": "ok"}
        targets = ("test_a",)
        projected = s.projection(baseline, targets)
        def check(rows, n=0):
            return s.audit_projection(baseline, rows, n, projected, targets)

        self.assertEqual(check(baseline), "observed agreement")
        altered = {**baseline, "test_b.C.test_y": "FAIL"}
        self.assertEqual(projected, s.projection(altered, targets))
        self.assertEqual(check(altered), "full")
        self.assertEqual(check(projected), "full")
        self.assertEqual(check(baseline, 1), "full")
        self.assertEqual(check(None), "full")

    def test_two_red_controls_leave_a_reader_only_projection_unchanged(self):
        rows = {target + ".test_example": "ok" for target in replay.BOTH}
        damaged = dict(rows)
        damaged[s.CHECKS[2] + ".test_example"] = "ERROR"
        damaged[s.CHECKS[3] + ".test_example"] = "FAIL"
        result = s.compare_history(rows, damaged, 7)
        self.assertTrue(result["readers"]["false_agreement"])
        self.assertFalse(result["checks"]["false_agreement"])
        self.assertEqual(result["both"]["failures"], 1)
        self.assertEqual(result["both"]["errors"], 1)

    def test_reject_unpublished_or_wrong_revision_streams(self):
        payload = b"counterfeit"
        pin = {"bytes": len(payload), "sha256": sha256(payload).hexdigest()}
        for tip in (s.TIPS[0], s.TIPS[2]):
            meta = dict(tip=tip, exit=0)
            meta.update({"suite.err": pin, "suite.out": pin})
            with patch.object(Path, "read_bytes", side_effect=[json.dumps(meta).encode(), payload]):
                with self.assertRaises(ValueError):
                    s.evidence(Path("untrusted"), 2)

    def test_module_table_binds_order_but_public_status_omits_skip_reason(self):
        rows = {"test_a.C.test_x": "ok", "test_a.C.test_y": "skipped 'one'"}
        self.assertNotEqual(s.module_table(rows), s.module_table(dict(reversed(rows.items()))))
        other = {**rows, "test_a.C.test_y": "skipped 'two'"}
        self.assertEqual(s.module_table(rows), s.module_table(other))
        self.assertNotEqual(s.outcomes_digest(rows), s.outcomes_digest(other))

    def test_parallel_partition_keeps_the_historical_interaction(self):
        self.assertEqual(replay.MODES["parallel"], ("checks", "readers"))
        self.assertFalse(set(s.CHECKS) & set(s.READERS))
        self.assertEqual(replay.BOTH, tuple(sorted(set(s.CHECKS) | set(s.READERS))))
        self.assertEqual(tuple(x.split(".")[0] for x in s.CHECKS), (
            "test_algorithms_ingest", "test_gloss", "test_measurement_tools",
            "test_onestep_census", "test_retraction_closure", "test_when_to_ask_prereg",
        ))


class PublishedResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((ROOT / "experiments/results/release_shadow_v026.json").read_bytes())

    def test_historical_false_agreement_and_missing_coverage_are_visible(self):
        self.assertFalse(self.doc["release_authorized"])
        for index, failures in enumerate((1, 0)):
            run = self.doc["history"][s.TIPS[index][:7]]
            self.assertEqual((run["missing"], run["setup_errors"]), (124, 7))
            self.assertEqual((run["skip_events"], run["statuses"]["skipped"]), (16, 9))
            self.assertTrue(run["readers"]["false_agreement"])
            self.assertEqual(run["both"]["failures"], failures)
            self.assertEqual(run["both"]["errors"], 4)
            self.assertEqual(run["both"]["omitted_bad_methods"], 5)

    def test_same_commit_comparison_is_a_subset_even_with_perfect_agreement(self):
        self.assertEqual(self.doc["tip"], s.TIPS[2])
        modes = self.doc["modes"]
        for name, count in (("focused", 25), ("serial", 66), ("parallel", 66)):
            result = modes[name]
            self.assertEqual((result["matched"], result["skipped"]), (count, 1))
            self.assertEqual(result["omitted"], 3322 - count)
            self.assertEqual(len(result["samples"]), 3)
        self.assertEqual(modes["serial"]["id_status_sha256"], modes["parallel"]["id_status_sha256"])
