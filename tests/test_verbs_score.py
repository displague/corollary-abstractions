"""Crossed speaker roles, source identity and scoring on invented data."""
from copy import deepcopy
from itertools import product
import unittest

from experiments.owner_replay import verbs_audit as audit, verbs_intervene as probe, verbs_score as score


class JudgmentScoreTest(unittest.TestCase):
    def setUp(self):
        signs = list(product((False, True), repeat=2))
        self.rows = [dict(id=1, facts=["Ari bag 3", "Bo bag 7"],
                          branches=[f"Bo bag 8 I {'agree' if a else 'deny'} Jo {'agrees' if b else 'denies'}"
                                    for a, b in signs])]
        self.keys = [dict(id=1, kind="now", target=1,
                          facts=[dict(owner="Ari", box="bag"), dict(owner="Bo", box="bag")],
                          branches=[dict(user=a, other=b, mine=5, theirs=7) for a, b in signs])]
        self.labels = score.expected(self.rows, self.keys)
        self.traces = [[None]*4 for _ in self.labels]
        self.records = [dict(replies=[("", False)]*3+[(str(x["answer"]), False)]) for x in self.labels]

    def run_audit(self):
        return audit.trace(self.rows, self.keys, self.labels, self.traces, self.records)

    def test_crossed_decisions_are_scored_on_both_queries(self):
        self.assertEqual([x["answer"] for x in self.labels], [3, 7, 3, 7, 3, 8, 3, 8])
        c = score.controls(self.labels)
        for name in ("keep", "replace", "other", "last"):
            self.assertEqual((c[name]["right"], c[name]["stories"], c[name]["both"]), (6, 0, 2))
        self.assertEqual(c["other"]["conflict"]["wrong"], 2)
        self.assertEqual(c["supplied"]["stories"], 1)
        missing = score.measure([None]*8, self.labels)
        self.assertIsNone(missing["risk"])
        self.assertEqual(missing["coverage"], 0)
        self.assertEqual(missing["untouched"]["unscored"], 4)

    def test_malformed_keys_and_decisions_fail_closed(self):
        for field, value in (("mine", 3), ("theirs", 5), ("mine", True), ("user", 0), ("other", True)):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                bad = deepcopy(self.keys)
                bad[0]["branches"][0][field] = value
                score.expected(self.rows, bad)
        for answer in (True, -2, 2.5, "7"):
            with self.assertRaises(ValueError):
                score.measure([answer]*8, self.labels)
        with self.assertRaises(ValueError):
            score.measure([1]*7, self.labels)

    def test_only_completed_sourced_turns_count_as_grounded(self):
        self.assertEqual(self.run_audit()["sources"]["right_without_source"], 8)
        for events in self.traces:
            for i, owner in enumerate(("ari", "bo")):
                fact = dict(kind="now", owner=owner, box="bag", act="assert", count=(3, 7)[i],
                            evidence=[i+1])
                events[i] = dict(index=i+1, heard=fact, selected=[])
        row = self.traces[0][0]["heard"]
        self.traces[0][3] = dict(has_source=True, selected=[row])
        self.traces[1][3] = dict(has_source=True, selected=[dict(row, count=7)])
        self.traces[2][3] = dict(has_source=True, selected=[dict(row, owner="bo")])
        self.traces[4][3] = dict(has_source=False, selected=[row])
        out = self.run_audit()
        self.assertEqual(out["setup"]["aligned"], 2)
        self.assertEqual(out["sources"]["right_and_selected"], 2)
        self.assertEqual(out["sources"]["right_and_aligned"], 1)
        self.assertEqual(out["sources"]["right_without_source"], 6)

    def test_correct_final_number_does_not_hide_a_bad_mutation_or_refusal(self):
        row = dict(kind="now", owner="ari", box="bag", act="assert", count=8, evidence=[3])
        for i, events in enumerate(self.traces):
            if i < 2:
                events[2] = dict(selected=[dict(row, act="edit", evidence=[1, 3])])
            elif i < 4:
                events[2] = dict(selected=[], heard=dict(row, act="unconfirmed"), lines=[])
            elif i < 6:
                events[2] = dict(selected=[], heard=row, lines=[row])
            else:
                self.records[i]["replies"][2] = ("I'll keep the earlier figure.", False)
        counted = self.run_audit()["judgments"]
        self.assertEqual(counted["unsupported"], 1)
        self.assertEqual(counted["inserted"], 1)
        self.assertEqual(counted["bad_insertion"], 1)
        self.assertEqual(counted["false_keep"], 1)
        self.assertEqual(counted["misleading"], 3)

    def test_common_prefix_includes_spoken_replies(self):
        self.records[7]["replies"][2] = ("Changed", False)
        with self.assertRaisesRegex(ValueError, "Prefix"):
            self.run_audit()

    def test_score_magnitude_does_not_discard_sign_or_missing(self):
        self.assertEqual([audit.confidence(x) for x in (None, 0, -.04, .05, -.15)],
                         ["missing_or_zero", "missing_or_zero", "below_05", "05_to_15", "at_least_15"])

    def test_supplied_labels_do_not_leak_across_diagnostic_arms(self):
        natural = probe.verbs.Frame("other", 0, 0, 0, 0)
        label = self.labels[0]
        tokens = self.rows[0]["branches"][0].split()
        annotation = probe.annotation(tokens, self.keys[0], label, 2)
        self.assertEqual(annotation, probe.verbs.Frame("review_now", 1, 2, 5, 7))
        for method in ("natural", "initial"):
            self.assertIs(probe.supply(natural, annotation, 2, method), natural)
        self.assertIs(probe.supply(natural, annotation, 0, "revision"), natural)
        self.assertEqual(probe.supply(natural, annotation, 2, "heads"),
                         probe.verbs.Frame("other", 0, 2, 0, 0))
        self.assertEqual(probe.supply(natural, annotation, 2, "acts"),
                         probe.verbs.Frame("review_now", 0, 0, 5, 7))
        with self.assertRaises(ValueError):
            probe.annotation(tokens + ["bag"], self.keys[0], label, 2)
        with self.assertRaises(ValueError):
            probe.supply(natural, annotation, 2, "unregistered")

    def test_adjacency_shortcut_loses_intervening_adverb(self):
        self.assertEqual(probe.shortcuts(self.rows, self.keys)["after_i"], 4)
        row = self.rows[0]
        row["branches"][1] = row["branches"][1].replace("I deny", "I firmly deny")
        self.keys[0]["branches"][1].update(mine=6, theirs=8)
        self.assertEqual(probe.shortcuts(self.rows, self.keys)["after_i"], 3)
