"""Synthetic checks for the fixed-budget stance comparison in ADR 0052."""

from importlib.util import find_spec
import hashlib
import json
from pathlib import Path
from random import Random
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request
from reader_registry import Registry


@unittest.skipUnless(find_spec("torch"), "optional stance reader")
class StanceTrainingTests(unittest.TestCase):
    def test_each_group_has_eight_meanings_and_exact_addresses(self):
        from scope_reader import FLAGS, LABELS
        from train_stance import group
        rng = Random(802)
        direct = [("direct", act, None) for act in ("assert", "deny", "uncertain")]
        reports = [("attributed", "assert", (False, False)), ("attributed", "deny", None),
                   ("attributed", "uncertain", (False, True)), ("attributed", "uncertain", (True, False)),
                   ("attributed", "uncertain", (True, True))]
        for _ in range(24):
            meanings = []
            for turn, (label, *positions) in group(rng):
                act, scope, source = LABELS[label]
                self.assertEqual(scope, "individual")
                meanings.append((source, act, FLAGS.get(label)))
                expected = [turn.tokens.index(w) for w in ("ziv", "pebs", "7", "riva")]
                expected.append(turn.tokens.index("sion") if source == "attributed" else -100)
                self.assertEqual(positions, expected)
                if label in FLAGS:
                    words = set(turn.tokens)
                    self.assertEqual(FLAGS[label], (
                        bool(words & {"thinks", "guesses", "suspects", "believes"}),
                        bool(words & {"might", "could", "may"})))
            self.assertCountEqual(meanings, direct + reports)

    def test_only_partial_reports_allow_refinement_with_unchanged_positions(self):
        from train_stance import PARTIAL, SPLIT, compatible
        from scope_reader import ASSERT
        old = (PARTIAL, 5, 8, 7, 2, 0)
        for label in SPLIT:
            new = (label, *old[1:])
            self.assertTrue(compatible(new, new))
            self.assertTrue(compatible(old, new))
            self.assertFalse(compatible(new, old))
            for i in range(1, len(new)):
                self.assertFalse(compatible(old, (*new[:i], 4, *new[i+1:])))
        self.assertFalse(compatible(old, (ASSERT, *old[1:])))

    def test_contrast_checks_both_replay_and_new_rows_after_masking(self):
        import train_stance as train
        turn = request("Sion thinks Riva's ziv holds 7 pebs.")
        other = request("Sion guesses Riva's ziv holds 7 pebs.")
        target = (train.SPLIT[0], 5, 8, 7, 2, 0)
        key = tuple(map(tuple, train.encode(turn, {})))
        replay = {key: (train.PARTIAL, *target[1:])}
        wrong = (train.SPLIT[1], *target[1:])
        with patch.object(train, "group", return_value=[(turn, target)]):
            self.assertEqual(train.contrast({}, replay, n=1), [[(*key, target)]])
            with self.assertRaisesRegex(ValueError, "Inconsistent labels"):
                train.contrast({}, {key: wrong}, n=1)
        with patch.object(train, "group", side_effect=[[(turn, target)], [(other, wrong)]]):
            with self.assertRaisesRegex(ValueError, "Inconsistent labels"):
                train.contrast({}, replay, n=2)

    def test_schedules_share_replay_and_preserve_whole_contrast_groups(self):
        import torch
        from train_stance import batches
        count, groups, steps = 37, 5, 3
        replay = batches(11, count, 0, steps=steps)
        balanced = batches(11, count, groups, steps=steps)
        self.assertEqual(replay.shape, (steps, 256))
        self.assertEqual(balanced.shape, replay.shape)
        self.assertTrue(((0 <= replay) & (replay < count)).all())
        self.assertTrue(torch.equal(replay[:, :192], balanced[:, :192]))
        blocks = (balanced[:, 192:]-count).reshape(steps, 8, 8)
        self.assertTrue(((0 <= blocks) & (blocks < 8*groups)).all())
        self.assertTrue((blocks[:, :, 0] % 8 == 0).all())
        self.assertTrue(torch.equal(blocks, blocks[:, :, :1] + torch.arange(8)))
        self.assertTrue(torch.equal(balanced, batches(11, count, groups, steps=steps)))
        self.assertFalse(torch.equal(balanced, batches(23, count, groups, steps=steps)))

    def test_parent_hash_and_vocabulary_fail_before_dataset_construction(self):
        import train_stance as train
        root = Path(self.enterContext(TemporaryDirectory()))
        parent = root/"report-readers"
        parent.mkdir()
        hashes = {}
        for seed in train.SEEDS:
            path = parent/f"full-{seed}.pt"
            path.write_bytes(b"synthetic")
            hashes[path.relative_to(root).as_posix()] = hashlib.sha256(b"synthetic").hexdigest()
        (root/"report_trial.json").write_text(json.dumps(dict(hashes=hashes)), encoding="utf-8")
        loader = Mock(side_effect=[Mock(vocab={"is": 3}), Mock(vocab={"is": 3}), Mock(vocab={"can": 3})])
        with patch.object(sys, "argv", ["train_stance", "--audit"]), patch.multiple(
                train, ROOT=root, PARENT=parent, DIRECTORY=root/"stance-readers",
                torch=Mock(), parent=loader, dataset=Mock(side_effect=AssertionError("unexpected replay"))):
            with self.assertRaisesRegex(ValueError, "Mismatched vocabularies"):
                train.main()
            (parent/"full-11.pt").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "Changed parent"):
                train.main()


@unittest.skipUnless(find_spec("torch"), "optional stance reader")
class StanceLoadingTests(unittest.TestCase):
    def setUp(self):
        import torch
        self.enterContext(torch.random.fork_rng(devices=[]))
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.directory = self.root/"stance-readers"
        self.directory.mkdir()

    def test_metadata_rejects_unknown_arm_or_seed_and_mismatched_files(self):
        import torch
        from stance_reader import load, metadata
        for arm, seed in (("full", 11), ("balanced", 12)):
            with self.assertRaises(ValueError):
                metadata(arm, seed)
        fields = metadata("balanced", 11)
        for key, wrong in dict(version=2, arm="rehearsal", seed=23, roles=(), classes=(), flags={}).items():
            with self.subTest(field=key):
                torch.save({**fields, key: wrong}, self.directory/"balanced-11.pt")
                with self.assertRaisesRegex(ValueError, "Unexpected stance checkpoint"):
                    load(self.directory, "balanced", 11)

    def test_registration_loads_both_seed_panels_without_replacing_the_active_reader(self):
        import torch
        from scope_reader import Detailed
        from stance_reader import Panel, register
        from owner_reader import ROLES, CLASSES
        from scope_reader import FLAGS
        vocab = {"is": 3}
        source = Detailed(vocab, "full").state_dict()
        arms = ("rehearsal", "balanced")
        for arm in arms:
            for seed in (11, 23, 47):
                source["intent.2.bias"][0] = seed
                torch.save(dict(version=1, arm=arm, seed=seed, roles=ROLES, classes=CLASSES,
                                flags=FLAGS, vocab=vocab, state=source), self.directory/f"{arm}-{seed}.pt")
        registry = Registry()
        registry.register("owners", 1, "full", Mock)
        register(registry, self.root)
        self.assertEqual(registry.active("owners"), "full")
        for arm in arms:
            panel = registry.bind("owners", 1, name=arm).load()
            self.assertIsInstance(panel, Panel)
            for model, seed in zip(panel.models, (11, 23, 47), strict=True):
                self.assertIsInstance(model, Detailed)
                self.assertEqual((model.arm, model.vocab, model.training), (arm, vocab, False))
                self.assertEqual(model.intent[-1].bias[0].item(), seed)
