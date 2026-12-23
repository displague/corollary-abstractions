"""Independent controls for the number-link comparison."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
import attachment_evaluation as a


class UnitHeads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = a.saved()["evidence"]

    def test_document_folds_and_lost_controls(self):
        training = self.data["training"]
        self.assertEqual((training["eligible"], training["total"]), (577, 592))
        self.assertEqual(training["arms"]["lexical"]["wins_by_fold"], [107, 139, 117, 103, 86])
        self.assertEqual((len(training["gained"]), len(training["lost"])), (65, 13))
        folds = a.frozen()[1]
        folds[1]["rows"][0][0] = folds[0]["rows"][0][0]
        with self.assertRaisesRegex(ValueError, "overlap"):
            a.cross_validate(folds)

    def test_different_denominators_and_repeated_unit(self):
        self.assertEqual(self.data["mixed"]["immediate"]["heads"].count("c"), 64)
        self.assertEqual(self.data["mixed"]["lexical"]["heads"].count("c"), 72)
        self.assertEqual(self.data["mixed"]["ranked"]["rates"].count("c"), 22)
        # Two possible source offsets for the same spelling.
        row = self.data["proposals"][28]
        left, right = row["joins"]
        self.assertNotEqual(left["base"], right["base"])
        self.assertIsNone(a.pick(row, "ranked")[1])
        self.assertEqual(len(a.pick(row, "ranked")[0]), 3)

    def test_abstains_on_budget_and_tied_roles(self):
        row = deepcopy(self.data["proposals"][18])
        self.assertTrue(a.pick(row, "ranked")[1])
        for head in row["heads"]:
            head["score"] = 0
        self.assertIsNone(a.pick(row, "ranked")[1])
        row["incomplete"] = True
        for arm in a.ARMS:
            self.assertEqual(a.pick(row, arm), ({}, None))

    def test_wrong_archived_features_do_not_pass(self):
        row = deepcopy(self.data["proposals"][0])
        row["heads"][0]["score"] += 0.1
        with self.assertRaisesRegex(ValueError, "head evidence"):
            a.validate_candidates(a.prior.inputs("open")[0], row)

    def test_selection_independent_of_labels(self):
        row = self.data["proposals"][0]
        history = a.prior.inputs("open")[0]
        label = a.sources()[0]
        before = deepcopy(row)
        label["base"] = [0, 0, 1]
        self.assertEqual(a.grade([history], [row], [label])["ranked"]["rates"], "w")
        self.assertEqual(row, before)

    def test_independent_witness_checker_rejects_wrong_lemma(self):
        h = ["A vase holds 2 buds.", "4 vases", "Why?"]
        ref = dict(source=0, base=[0, 2, 6], exact=[2, 4], related=[], conflicts=[], selected=True)
        row = dict(heads=[dict(word=[1, 2, 7])], morphology=[ref],
                   joins=[dict(source=0, base=ref["base"], witnesses=ref["exact"])])
        line = "1\tvases\tvase\tNOUN\tNNS\tNumber=Plur\t0\troot\t_\t_\n"
        data = "# newdoc id = a\n"+line+"# newdoc id = b\n"+line
        a.check_witnesses([h], [row], data)
        for bad in (data.replace("vase\t", "vane\t"), data.replace("id = b", "id = a")):
            with self.assertRaisesRegex(ValueError, "noun witness"):
                a.check_witnesses([h], [row], bad)
