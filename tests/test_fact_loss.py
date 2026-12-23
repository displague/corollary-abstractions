"""Small counterexamples for the opened interventions and representation bounds."""
from dataclasses import replace
import unittest

from experiments.owner_replay import contrast_score, fact_loss, frame_inputs, verbs
from experiments.owner_choice import learn


class LossTest(unittest.TestCase):
    def setUp(self):
        self.fact = verbs.Frame("now", 1, 4, 0, 0)
        self.proposal = verbs.Frame("review_limit", 6, 7, 9, 12)

    def test_only_requested_addresses_change(self):
        before = self.fact
        expected = dict(act=replace(before, act="review_limit"), head=replace(before, box=7),
                        owner=replace(before, owner=6), objects=replace(before, owner=6, box=7),
                        verbs=replace(before, mine=9, theirs=12))
        self.assertEqual(set(expected), set(fact_loss.FIELDS))
        for mode, target in expected.items():
            for step in range(3):
                self.assertEqual(fact_loss.intervene(before, self.proposal, step, mode), target)
        with self.assertRaises(ValueError):
            fact_loss.intervene(before, self.proposal, 2, "guess")

    def test_supplied_stage_is_isolated(self):
        for mode, indices in (("natural", ()), ("initial", (0, 1)), ("revision", (2,)), ("all", (0, 1, 2))):
            for step in range(3):
                a, b = self.fact, self.proposal
                self.assertIs(fact_loss.intervene(a, b, step, mode), b if step in indices else a)

    def test_bounds_count_occurrences_and_keep_numeric_values_hidden(self):
        now = learn.tokenize("Nia got 23 spools.")
        permission = learn.tokenize("Nia kept 12 spools.")
        other = replace(self.fact, act="limit")
        lines = [(now, self.fact), (permission, other), (now, self.fact), (now, self.fact)]
        report = frame_inputs.collisions(lines, {}, paired=True)
        self.assertEqual(report["words"], dict(lines=4, distinct=1, repeated=1, conflicts=1,
                                               ceiling=3, pairs=2, identical=2, incompatible=1))
        self.assertEqual(report["shape"], report["words"])
        self.assertEqual(report["surface"]["ceiling"], 4)
        recovered = frame_inputs.collisions(lines, {"got": 4})
        self.assertEqual(recovered["words"]["ceiling"], 4)
        self.assertEqual(recovered["shape"]["ceiling"], 3)
        self.assertNotIn("pairs", recovered["words"])
        self.assertEqual(frame_inputs.signatures(["42"], {}), frame_inputs.signatures(["5"], {}))

    def test_rejected_insertions_exclude_bad_approvals_and_second_questions(self):
        labels = [dict(user=sign) for sign in (True, True, False, False, False, False)]
        audit = dict(judgments=dict(inserted=2),
                     mistakes=[dict(first_session=i, inserted=i != 4) for i in (0, 2, 4)])
        self.assertEqual(fact_loss.probe.rejected_insertions(audit, labels), dict(inserted=1, proposals=2))
        for invalid in (0, -2, 3, 6):
            audit["mistakes"][1]["first_session"] = invalid
            with self.assertRaises(ValueError):
                fact_loss.probe.rejected_insertions(audit, labels)

    def test_flags_and_case_are_distinct_from_word_identity(self):
        def signature(word):
            return frame_inputs.signatures([word], {})
        self.assertNotEqual(signature("Nia")["words"], signature("nia")["words"])
        self.assertNotEqual(signature("bins")["words"], signature("bin")["words"])
        self.assertEqual(signature("Nia")["surface"], signature("nia")["surface"])

    def test_refuse_partial_or_unusable_inputs(self):
        for tokens in ([], ["x"] * learn.WIDTH):
            with self.assertRaises(ValueError):
                frame_inputs.signatures(tokens, {})
        for lines in ([], [(["x"], self.fact)]):
            with self.assertRaises(ValueError):
                frame_inputs.collisions(lines, {}, paired=True)
        with self.assertRaises(ValueError):
            contrast_score.hits([True, True, False])

    def test_mark_uses_one_based_token_indices_and_requires_one_noun(self):
        label = ("Nia", "now", "spools")
        tokens = learn.tokenize("Nia has 9 spools.")
        self.assertEqual(contrast_score.mark(tokens, label), self.fact)
        for invalid in (tokens + ["spools"], tokens + ["Nia"], tokens + ["3"], tokens[1:]):
            with self.assertRaises(ValueError):
                contrast_score.mark(invalid, label)
        for bad in (None, ("Nia", "guess", "spools"), ("Nia", "now", "9"), ("Nia", "now", "Nia")):
            with self.assertRaises(ValueError):
                contrast_score.mark(tokens, bad)

    def test_head_controls_distinguish_modifier_from_following_material(self):
        self.assertEqual(contrast_score.offset(["Nia", "has", "7", "bins"], self.fact), 1)
        self.assertEqual(contrast_score.offset(["Nia", "has", "7", "blue", "bins"], replace(self.fact, box=5)), 2)
        self.assertEqual(contrast_score.controls(learn.tokenize("Nia has 3 blue bins of pins.")),
                         dict(first=4, last=7))
        self.assertEqual(contrast_score.controls(learn.tokenize("Nia has 3.")), dict(first=None, last=2))

    def test_complete_pair_needs_both_and_split_is_never_no_verb(self):
        self.assertEqual(contrast_score.hits([True, True, False, True]),
                         dict(right=3, both=1, codes="++-+"))
        line = (learn.tokenize("Nia has 9 spools."), self.fact)
        votes = [replace(self.fact, mine=None), self.fact] * 8 + [self.fact] * 16
        result = contrast_score.assess([line]*32, {"test": votes}, {})
        self.assertEqual(result["all"]["methods"]["test"]["split"], 8)
        self.assertEqual(result["kind"]["methods"]["test"]["exact"]["both"], 0)
        self.assertEqual(result["head"]["methods"]["test"]["exact"]["both"], 8)
        self.assertEqual(result["all"]["methods"]["test"]["head"]["right"], 32)
