"""ADR 0070 checkpoint and pairing checks using only in-memory fixtures."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from reader_registry import Registry


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional measurement readers")
class MeasurementReaderTests(unittest.TestCase):
    def setUp(self):
        import measurement_reader
        import torch
        self.reader = measurement_reader
        self.root = Path("synthetic")
        # Exercise strict state loading with two tensors, without constructing a reader.
        self.net = torch.nn.Module()
        self.net.encoder = torch.nn.Parameter(torch.ones(2), requires_grad=False)
        self.net.pointer = torch.nn.Parameter(torch.zeros(3))
        self.build = self.enterContext(patch.object(self.reader.binding, "build",
                                                   return_value=(self.net, "parent")))
        self.disk = self.enterContext(patch.object(torch, "load"))

    def checkpoint(self, arm="passage"):
        state = deepcopy(self.net.state_dict())
        state["pointer"].fill_(.25)
        return dict(version=1, arm=arm, seed=11, parent="parent", examples=arm+"-inputs",
                    roles=self.reader.binding.ROLES, kinds=self.reader.binding.KINDS,
                    encoder="frozen", state=state)

    def load(self, checkpoint, arm="passage"):
        self.disk.return_value = checkpoint
        return self.reader.load(self.root, arm, 11, arm+"-inputs")

    def test_load_uses_the_matching_frozen_parent_and_restores_the_new_weights(self):
        for arm in ("passage", "measurement"):
            with self.subTest(arm=arm):
                self.net.train()
                self.net.pointer.detach().zero_()
                net = self.load(self.checkpoint(arm), arm)
                self.build.assert_called_with(self.root, "frozen", 11)
                self.disk.assert_called_with(self.root/"scope-readers"/f"{arm}-11.pt",
                                             weights_only=True, map_location="cpu")
                self.assertFalse(net.training)
                self.assertFalse(net.encoder.requires_grad)
                self.assertTrue((net.encoder == 1).all())
                self.assertTrue((net.pointer == .25).all())

    def test_invalid_arm_or_seed_fails_before_accessing_any_checkpoint(self):
        for arm, seed in (("frozen", 11), ("passage", 42)):
            with self.assertRaises(ValueError):
                self.reader.load(self.root, arm, seed, "unused")
        self.build.assert_not_called()
        self.disk.assert_not_called()

    def test_rejects_unrelated_checkpoint_metadata(self):
        changes = dict(version=2, arm="measurement", seed=23, parent="other", examples="other",
                       roles=(), kinds=(), encoder="tuned", unexpected=True)
        for key, value in changes.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.load(dict(self.checkpoint(), **{key: value}))

    def test_rejects_changed_frozen_weights_and_corrupt_heads(self):
        import torch
        for key, value, error in (
                ("encoder", torch.zeros(2), ValueError),
                ("pointer", torch.ones(3, dtype=torch.float64), ValueError),
                ("pointer", torch.full((3,), float("inf")), ValueError),
                ("pointer", torch.full((3,), float("nan")), ValueError),
                ("pointer", torch.ones(4), RuntimeError),
                ("extra", torch.ones(1), RuntimeError)):
            with self.subTest(key=key, value=value):
                checkpoint = self.checkpoint()
                checkpoint["state"][key] = value
                with self.assertRaises(error):
                    self.load(checkpoint)

    def test_registration_preserves_default_and_binds_each_arm_to_its_own_digest(self):
        registry, prior = Registry(), Mock()
        registry.register("owners", 1, "existing", lambda: prior)
        audits = {arm: {"digest": arm+"-inputs"} for arm in ("passage", "measurement")}
        with patch.object(self.reader, "load") as load:
            self.reader.register(registry, self.root, prior, audits)
            load.assert_not_called()
            self.assertEqual(registry.active("owners"), "existing")
            for arm in audits:
                models = tuple(Mock() for _ in range(3))
                load.reset_mock()
                load.side_effect = models
                panel = registry.bind("owners", 1, name="scope-"+arm).load()
                self.assertIsInstance(panel, self.reader.binding.Compose)
                self.assertIs(panel.prior, prior)
                self.assertEqual(panel.models, models)
                self.assertEqual(load.call_args_list, [
                    call(self.root, arm, seed, arm+"-inputs") for seed in (11, 23, 47)])

    def test_training_verification_binds_digests_and_checks_both_move_masks(self):
        import numpy as np
        import train_scope
        counts = [19200, 19200, 4800, 4800, 4800, 4800]
        labels = np.repeat(np.arange(6), counts)
        # Only the row differences matter here. The generator tests cover encoding.
        x = np.zeros((len(labels), 1, 1), dtype=np.int16)
        y = np.column_stack((labels, np.zeros_like(labels)))
        u, v = x.copy(), y.copy()
        u[labels >= 2] = 1
        v[labels >= 2, 1] = 1
        audits = {k: dict(digest=d, counts=counts.copy()) for k, d in train_scope.EXPECTED.items()}
        data = dict(passage=(x, y, audits["passage"]), measurement=(u, v, audits["measurement"]))
        train_scope.verify(data)
        for array, index in ((u, (0, 0, 0)), (u, (-1, 0, 0)), (v, (19200, 1)),
                             (v, (-1, 1)), (v, (-1, 0))):
            with self.subTest(index=index):
                array[index] ^= 1
                with self.assertRaises(ValueError):
                    train_scope.verify(data)
                array[index] ^= 1
        for key, value in (("digest", "different"), ("counts", counts[::-1])):
            with patch.dict(audits["measurement"], {key: value}), self.assertRaises(ValueError):
                train_scope.verify(data)
