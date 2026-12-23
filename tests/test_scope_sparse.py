"""Synthetic sparse scope tests. Only the registered training constructions are read."""

from importlib.util import find_spec
import json
import unittest
from unittest.mock import patch

from experiments.owner_replay import scope_sparse as sparse


@unittest.skipUnless(find_spec("torch"), "training requires Torch")
class SparseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)
        cls.model = sparse.Sparse()

    def test_training_identity_and_cost(self):
        info = self.model.metadata
        self.assertEqual(info, sparse.Sparse().metadata)
        self.assertEqual(info["training"], 200)
        self.assertEqual(info["source_sha256"], sparse.SOURCE)
        self.assertEqual((info["features"], info["coefficients"]), (406, 1624))
        self.assertGreater(info["bytes"], 0)
        self.assertEqual(len(info["sha256"]), 64)
        self.assertEqual(json.loads(json.dumps(info)), info)
        with patch.object(sparse.Path, "read_text", return_value="{}"):
            with self.assertRaisesRegex(ValueError, "Changed property training"):
                sparse.Sparse()

    def test_training_diagnostic(self):
        self.assertEqual(sparse.diagnostics(), {"shared": 166, "direct": 113, "total": 200})

    def test_predict_both_attributes_in_two_speech_acts(self):
        for label, text in (
            ("limit", "Veyro's vault has a maximum capacity of 42 claspins."),
            ("now", "Currently Veyro has 13 claspins in her vault."),
            ("ask_limit", "What's the capacity of Veyro's vault in claspins?"),
            ("ask_now", "How many claspins does Veyro have in the vault right now?"),
            ("other", "Could you describe the color of this vault?"),
            ("other", "Veyro claspins"),
        ):
            with self.subTest(label=label, text=text):
                self.assertEqual(self.model.classify(text), label)

    def test_unseen_words_and_values_never_enter_the_fitted_state(self):
        before = self.model.metadata.copy()
        for person, noun, amount in (("Veyro", "claspins", 0), ("Bevo", "yllis", 93)):
            example = f"{person}’s vault has a maximum capacity of {amount} {noun}."
            self.assertEqual(self.model.classify(example), "limit")
            self.assertEqual(set(sparse._terms(example)) - self.model.weights.keys(),
                             {person.casefold(), "vault", noun})
        self.assertEqual(before, self.model.metadata)

    def test_shared_words_find_the_source_without_a_place(self):
        rows = ["Veyro has 4 claspins.", "Rell has 2 claspins.",
                "Rell has 8 zwogs.", "Veyro has 12 zwogs."]
        question = "How many zwogs does Rell have?"
        self.assertEqual(self.model.select(rows, question), 2)
        self.assertEqual(self.model.select(rows[::-1], question), 1)
        self.assertEqual(self.model.select([rows[2]], question), 0)
        self.assertIsNone(self.model.select(rows[:2], question))

    def test_conflicting_sources_and_weak_support_remain_unbound(self):
        rows = ["Veyro holds 7 claspins.", "Veyro holds 0 claspins."]
        self.assertIsNone(self.model.select(rows, "How many claspins does Veyro have?"))
        self.assertIsNone(self.model.select(rows[:1], "How many claspins does Bevo have?"))
        self.assertIsNone(self.model.select([], "How many claspins does Bevo have?"))

    def test_frozen_overlap_control_can_misbind_two_distinct_roles(self):
        # Document the blind control's errors. A successor should decline both.
        row = ["Rell's vault has 7 claspins."]
        for wrong in ("What is the present count of zwogs in Rell’s vault?",
                      "What is the present count of claspins in Bevo’s vault?"):
            self.assertEqual(self.model.select(row, wrong), 0)
