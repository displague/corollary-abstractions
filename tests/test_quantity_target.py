"""Synthetic controls for the quantity target reader. No fitting or checkpoint files."""

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import LIMIT
from owned import CheckAssertion, NoteReading, Reading, ReportReading, request
from reader_registry import Registry


TURN = request("Pia's folbin holds 8 beads.")
BASE = Reading("assert", "individual", "direct", 3, 6, 5, 0)


@unittest.skipUnless(find_spec("torch"), "optional quantity target readers")
class QuantityTargetTests(unittest.TestCase):
    def test_capacity_never_adds_write_permission_and_abstention_vetoes_both_writes(self):
        from quantity_target import Refine
        owner, target = Mock(), Mock()
        reader = Refine(owner, target)
        for act in ("assert", "correct", "deny", "uncertain"):
            owner.classify.return_value = p = replace(BASE, act=act)
            target.classify.return_value = "capacity"
            self.assertIs(reader.classify(TURN), p)
            target.classify.return_value = None
            self.assertIs(reader.classify(TURN), p if act in ("deny", "uncertain") else None)
            for choice in ("report", "assert", True, ["contents"]):
                target.classify.return_value = choice
                self.assertIsNone(reader.classify(TURN))

    def test_relabeling_preserves_every_role_and_uses_typed_notes_only(self):
        from quantity_target import Refine
        owner, target = Mock(), Mock()
        owner.classify.return_value = replace(BASE, act="correct")
        reader = Refine(owner, target)
        for label in ("contents", "assume", "deny", "uncertain"):
            target.classify.return_value = label
            kind = NoteReading if label in ("contents", "assume") else Reading
            self.assertEqual(reader.classify(TURN), kind(label, "individual", "direct", 3, 6, 5, 0))
            target.classify.assert_called_once_with(TURN)
            target.classify.reset_mock()

    def test_reject_bad_addresses_and_leave_other_proposals_alone(self):
        from quantity_target import Refine
        owner, target = Mock(), Mock()
        reader = Refine(owner, target)
        for p in (replace(BASE, owner=False), replace(BASE, owner=-1), replace(BASE, unit=BASE.name),
                  replace(BASE, number=4), replace(BASE, speaker=4), replace(BASE, name=100)):
            owner.classify.return_value = p
            self.assertIsNone(reader.classify(TURN))
        for act in ("assert", "correct", "deny", "uncertain"):
            for split in (True, False):
                owner.classify.return_value = CheckAssertion(**vars(replace(BASE, act=act)), split=split)
                self.assertIsNone(reader.classify(TURN))
        for p in (None, "other", replace(BASE, act="ask", number=-1), replace(BASE, scope="class", owner=-1),
                  NoteReading(**vars(replace(BASE, act="contents"))),
                  ReportReading(**vars(replace(BASE, source="attributed", speaker=4)),
                                tentative=False, possible=False)):
            owner.classify.return_value = p
            self.assertIs(reader.classify(TURN), p)
        target.classify.assert_not_called()

    def test_votes_require_a_strict_majority_over_all_seeds_and_reject_bad_votes(self):
        from quantity_target import Panel, majority
        voters = [Mock() for _ in range(3)]
        for reader, vote in zip(voters, ("contents", None, "contents"), strict=True):
            reader.classify.return_value = vote
        self.assertEqual(Panel(iter(voters)).classify(TURN), "contents")
        for reader in voters:
            reader.classify.assert_called_once_with(TURN)
        for choices in ([], ["capacity", None], ["capacity", None, None],
                        ["capacity", "deny", None], ["capacity", "capacity", None, None],
                        ["capacity", "capacity", "other"], ["capacity", "capacity", []]):
            self.assertIsNone(majority(choices))

    def test_confidence_gate_and_malformed_scores(self):
        import torch
        from quantity_target import LABELS, Reader
        model = Reader({"holds": 3}, "plain")
        n = len(LABELS)
        with patch.object(model, "forward") as forward:
            for i, label in enumerate(LABELS):
                for prob in (.79, .81):
                    scores = torch.full((1, n), (1-prob)/(n-1))
                    scores[0, i] = prob
                    forward.return_value = scores.log()
                    self.assertEqual(model.classify(TURN), label if prob > .8 else None)
            for value in (None, torch.zeros(n), torch.zeros(1, n+1), torch.zeros(1, n, dtype=torch.long),
                          torch.full((1, n), float("nan")), torch.full((1, n), float("inf"))):
                forward.return_value = value
                with self.assertRaises(ValueError):
                    model.classify(TURN)

    def test_masking_collapses_numbers_and_unknown_tokens_before_sorting_and_padding(self):
        from quantity_target import ARMS, encode
        vocab = {"holds": 3, "eight": 4, "8": 5}
        for arm in ARMS:
            ids = encode(("pia", "holds", "eight", "beads"), vocab, arm)
            self.assertEqual(ids, encode(("jen", "holds", "8", "stones"), vocab, arm))
            expected = (1, 1, 2, 3) if arm == "sorted" else (1, 3, 2, 1)
            self.assertEqual(ids, expected+(0,)*(LIMIT-4))
        for tokens, arm in (((), "plain"), (("a",)*(LIMIT+1), "matched"), (("a",), "bad")):
            with self.assertRaises(ValueError):
                encode(tokens, vocab, arm)

    def test_matched_and_plain_have_identical_label_budgets_but_different_final_pairs(self):
        from train_quantity_target import ARMS, MARKERS, audit, data, encode, inputs
        rows, vocab = data(groups=4)
        self.assertEqual((rows, vocab), data(groups=4))
        self.assertTrue(MARKERS.isdisjoint(vocab))
        self.assertNotIn("7", vocab)
        for arm in ARMS:
            examples = list(inputs(rows, vocab, arm))
            self.assertEqual(len(examples), 32)
            for j, group in enumerate(rows):
                self.assertEqual(len(group), 10)
                ids, labels = zip(*examples[8*j:8*(j+1)], strict=True)
                self.assertEqual(labels, (0, 1, 2, 3, 4, 5, 0, 1))
                expected = group[:6]+(group[8:] if arm == "plain" else group[6:8])
                self.assertEqual(ids, tuple(encode(t, vocab, arm) for t in expected))
                self.assertCountEqual(group[6], group[7])
                self.assertEqual(ids[-1] == ids[-2], arm == "sorted")
            result = audit(rows, vocab, arm)
            self.assertEqual(result["counts"], dict(capacity=8, contents=8, deny=4,
                                                    uncertain=4, assume=4, report=4))
            self.assertEqual(result["conflicts"] > 0, arm == "sorted")
        for arm in ("matched", "plain"):
            with self.assertRaises(ValueError):
                audit(rows, {}, arm)

    def test_load_validates_metadata_vocabulary_and_parameters_without_reading_a_file(self):
        import torch
        import quantity_target as q
        seed, vocab = q.SEEDS[0], {"holds": 3}
        state = q.Reader(vocab, "matched").state_dict()
        metadata = dict(version=1, labels=q.LABELS, arm="matched", seed=seed, vocab=vocab, state=state)
        with patch.object(torch, "load", return_value=metadata) as read:
            model = q.load(Path("synthetic"), "matched", seed)
            read.assert_called_once_with(Path("synthetic")/f"matched-{seed}.pt", map_location="cpu",
                                         weights_only=True)
            self.assertFalse(model.training)
            for k, v in state.items():
                self.assertTrue(torch.equal(model.state_dict()[k], v))
            bad = dict(state)
            bad["words.weight"] = torch.full_like(bad["words.weight"], float("nan"))
            for change in (dict(version=0), dict(labels=q.LABELS[::-1]), dict(arm="sorted"),
                           dict(seed=seed+1), dict(vocab={}), dict(vocab={"holds": 2}),
                           dict(vocab={"holds": 3.0}), dict(vocab={1: 3}), dict(state=bad)):
                read.return_value = dict(metadata, **change)
                with self.assertRaises(ValueError):
                    q.load(Path("synthetic"), "matched", seed)

    def test_registration_is_lazy_and_keeps_arm_and_seeds_separate(self):
        import quantity_target as q
        registry, owner, root = Registry(), Mock(), Path("synthetic")
        registry.register("owners", 1, "original", lambda: owner)
        with patch.object(q, "load") as load:
            q.register(registry, root, owner)
            self.assertEqual(registry.active("owners"), "original")
            load.assert_not_called()
            for arm in q.ARMS:
                reader = registry.bind("owners", 1, name="target-"+arm).load()
                self.assertIs(reader.owner, owner)
                self.assertEqual(load.call_args_list, [call(root/q.DIRECTORY.name, arm, s) for s in q.SEEDS])
                load.reset_mock()
