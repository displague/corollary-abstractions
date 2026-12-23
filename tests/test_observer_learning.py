"""Observer supervision and inference contracts. No optimization or checkpoint loading."""

from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from math import log
from random import Random
from unittest import TestCase
from unittest.mock import Mock

import torch

from experiments.owner_replay import observer_fit as fit, observer_model as model


class SupervisionTests(TestCase):
    def test_partial_negative_marginalizes_three_acts_and_normalizes_heads_separately(self):
        scores = torch.tensor([[1, 2, 3, 4, 10]] * 3, dtype=torch.float64).log().requires_grad_()
        weights = torch.tensor([1, 2, 5], dtype=torch.float64)
        locations = weights.log().view(1, 3, 1).repeat(3, 1, 4).requires_grad_()
        acts = torch.tensor([4, fit.UNCONFIRMED, fit.IGNORE])
        slots = torch.full((3, 4), fit.IGNORE)
        slots[0, 0], slots[0, 2], slots[2, 3] = 0, 1, 2
        loss = fit.training_loss(scores, locations, acts, slots)
        expected_acts = -(log(10/20) + log((2+3+4)/20)) / 2
        expected_roles = -(log(1/8) + log(2/8) + log(5/8)) / 3
        self.assertAlmostEqual(loss.item(), expected_acts + 2*expected_roles, places=12)
        loss.backward()
        self.assertEqual(scores.grad[2].count_nonzero(), 0)
        self.assertTrue((scores.grad[1, 1:4] < 0).all())
        self.assertTrue((scores.grad[1, [0, 4]] > 0).all())
        self.assertTrue(torch.equal(locations.grad.abs().sum(1).ne(0), slots.ne(fit.IGNORE)))
        self.assertLess(locations.grad[0, 0, 0], 0)  # Null is an annotated address.

    def test_fully_unlabelled_batch_has_zero_loss_and_gradients(self):
        scores = torch.zeros(2, 5, requires_grad=True)
        locations = torch.zeros(2, 3, 4, requires_grad=True)
        loss = fit.training_loss(scores, locations, torch.full((2,), fit.IGNORE),
                                 torch.full((2, 4), fit.IGNORE))
        self.assertEqual(loss.item(), 0)
        loss.backward()
        self.assertEqual(scores.grad.count_nonzero(), 0)
        self.assertEqual(locations.grad.count_nonzero(), 0)

    def test_render_distinguishes_speaker_named_missing_and_unsupervised_roles(self):
        example = fit.Example("{observer} told {listener} that {owner} had {n} in {box}.",
                              0, "now", fit.ROLES)
        tokens, pointers = fit.render(example, Random(23))
        self.assertEqual(pointers, [5, 1, 3, 9])
        self.assertTrue(tokens[6].isdecimal())
        self.assertEqual((tokens, pointers), fit.render(example, Random(23)))
        first, pointers = fit.render(replace(example, first_person=True), Random(23))
        self.assertEqual(first, ["I", *tokens[1:]])
        self.assertEqual(pointers, [5, 0, 3, 9])
        partial = replace(example, text="{owner} has {n}.", supervised=("owner", "listener"))
        self.assertEqual(fit.render(partial, Random(23))[1], [1, fit.IGNORE, 0, fit.IGNORE])

    def test_render_reserves_one_address_for_null(self):
        row = fit.Example("word " * (fit.learn.WIDTH-1), 0, None, ())
        self.assertEqual(len(fit.render(row, Random(11))[0]), fit.learn.WIDTH-1)
        with self.assertRaisesRegex(ValueError, "truncate"):
            fit.render(replace(row, text=row.text+"word"), Random(11))

    def test_frozen_training_corpus_and_balance(self):
        raw = (fit.ROOT / "observer_fit.json").read_text(encoding="utf8")
        self.assertEqual(sha256(raw.encode()).hexdigest(), model.PIN)
        ledger = json.loads(raw)
        rows = list(fit.examples())
        self.assertEqual(ledger["examples"], len(rows))
        self.assertEqual(len(rows), 840)
        self.assertEqual(fit.fingerprint(rows), ledger["source"])
        self.assertEqual(Counter(r.act for r in rows),
                         {0: 296, 1: 40, 2: 40, 3: 40, 4: 64, fit.IGNORE: 248, fit.UNCONFIRMED: 112})
        for speaker, frames in ((False, rows[:80]), (True, rows[80:160])):
            self.assertEqual(len({r.text for r in frames}), 80)
            self.assertTrue(all(r.first_person == speaker and r.supervised == fit.ROLES for r in frames))
            self.assertEqual(Counter((r.act, r.kind) for r in frames),
                             {(a, k): 10 for a in range(4) for k in ("now", "limit")})
        vocab = fit.vocabulary(rows)
        self.assertEqual(set(vocab.values()), set(range(4, 158)))
        self.assertFalse(any(word.isdecimal() for word in vocab))


def voter(act, slots):
    scores = torch.zeros(1, 5)
    scores[0, act] = 1
    pointers = torch.zeros(1, fit.learn.WIDTH, 4)
    for col, pos in enumerate(slots):
        pointers[0, pos, col] = 1
    return Mock(arm="words", vocab={"told": 4}, return_value=(scores, pointers))


class InferenceTests(TestCase):
    def test_reading_resolves_only_named_alpha_tokens(self):
        reading = model.Reading("assert", 1, 2, 0, None)
        tokens = ["TaVi", "14"]
        self.assertEqual([reading.resolve(tokens, role) for role in fit.ROLES],
                         ["tavi", None, None, None])

    def test_strict_majority_with_null_address_and_abstention(self):
        self.assertEqual(model.majority([0, 1, 0]), 0)
        self.assertIsNone(model.majority(["edit", "edit", "deny", "report"]))
        self.assertIsNone(model.majority([1, 2, 3]))
        panel = model.Panel([voter(0, (1, 3, 2, 0)), voter(1, (3, 1, 2, 0)), voter(0, (1, 2, 3, 4))])
        self.assertEqual(panel(["Tavi", "Luro", "Kivo", "box"]), model.Reading("assert", 1, None, 2, 0))

    def test_panel_rejects_duplicate_or_incompatible_voters(self):
        a, b = (voter(0, (0,)*4) for _ in range(2))
        with self.assertRaises(ValueError):
            model.Panel([])
        with self.assertRaises(ValueError):
            model.Panel([a, a])
        b.arm = "shape"
        with self.assertRaises(ValueError):
            model.Panel([a, b])
        b.arm, b.vocab = a.arm, {"told": 5}
        with self.assertRaises(ValueError):
            model.Panel([a, b])

    def test_bad_input_or_nonfinite_vote_abstains_entirely(self):
        valid = voter(0, (0,)*4)
        empty = model.Reading(*(None,)*5)
        panel = model.Panel([valid])
        self.assertEqual(panel([]), empty)
        self.assertEqual(panel(["word"]*fit.learn.WIDTH), empty)
        valid.assert_not_called()
        for head, bad in ((0, float("nan")), (1, float("inf"))):
            broken = voter(0, (0,)*4)
            broken.return_value[head].flatten()[0] = bad
            panel = model.Panel([valid, voter(0, (0,)*4), broken])
            self.assertEqual(panel(["word"]), empty)

    def test_panel_and_sparse_features_mask_the_digit_value(self):
        a = ["Tavi", "told", "2"]
        b = ["Tavi", "told", "98765"]
        stub = voter(0, (0,)*4)
        panel = model.Panel([stub])
        panel(a)
        panel(b)
        left, right = stub.call_args_list
        for x, y in zip(left.args, right.args, strict=True):
            self.assertTrue(torch.equal(x, y))
        self.assertEqual(model.features(a), model.features(b))
        self.assertEqual(model.features(b)["told [MASK]"], 1)

    def test_sparse_control_preserves_unknowns_and_distinguishes_questions(self):
        # Assign fixed columns in lieu of fitting any ridge coefficients.
        sparse = object.__new__(model.Sparse)
        sparse.w = {"a": [3, 0, 2, 4, 0, 0, 1, 0],
                    "b": [0, 1, 0, 4, 0, 1, 0, 0],
                    "c": [0, 0, 0, 0, 3, 0, 0, 2]}
        self.assertEqual(sparse.scores(["unknown"]), (None, None))
        self.assertEqual(sparse.scores(["A"]), ("ask_limit", "unconfirmed"))
        self.assertEqual(sparse.scores(["A", "3"]), ("now", "unconfirmed"))
        self.assertEqual(sparse.scores(["B", "7"]), ("limit", "assert"))
        self.assertEqual(sparse.scores(["C", "8"]), ("other", "edit"))
