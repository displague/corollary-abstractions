"""Small in-memory tests for replay distillation and row isolation in ADR 0053."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))


@unittest.skipUnless(find_spec("torch"), "optional stance transfer")
class StanceTransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch
        cls.addClassCleanup(torch.set_num_threads, torch.get_num_threads())
        torch.set_num_threads(1)

    def setUp(self):
        import torch
        self.enterContext(torch.random.fork_rng(devices=[]))
        torch.manual_seed(514)

    def test_temperature_scaled_teacher_to_student_kl_averages_all_five_roles(self):
        import torch
        from train_stance_transfer import divergence
        # Reconstruct logits from probabilities at temperature two. The two
        # directions differ, and each role has its own distribution over tokens.
        for shape in ((2, 3), (2, 3, 5)):
            with self.subTest(shape=shape):
                p = torch.rand(shape, dtype=torch.float64).softmax(1)
                q = (3*torch.rand(shape, dtype=torch.float64)).softmax(1)
                expected = 4*(p*(p/q).log()).sum()/p.shape[0]
                if p.ndim == 3:
                    expected /= 5
                actual = divergence(2*q.log(), 2*p.log())
                torch.testing.assert_close(actual, expected)

    def test_loss_uses_soft_replay_targets_and_only_supervises_matched_rows(self):
        import torch
        from owner_reader import CLASSES
        from scope_reader import LABELS, SPLIT
        from train_stance_transfer import divergence, loss
        logits, links = torch.randn(4, len(LABELS)), torch.randn(4, 6, 5)
        teacher = torch.randn(2, len(LABELS)), torch.randn(2, 6, 5)
        direct = CLASSES.index(("assert", "individual", "direct"))
        y = torch.tensor([[-100]*6, [-100]*6, [direct, 3, 5, 4, 2, -100], [SPLIT[1], 3, 5, 4, 2, 0]])
        replay = divergence(logits[:2], teacher[0]) + divergence(links[:2], teacher[1])
        labels = logits.log_softmax(1)
        intent = -(labels[2, direct] + labels[3, SPLIT[1]])/2
        positions = links.log_softmax(1)
        observed = [positions[i, j, role] for i in (2, 3)
                    for role, j in enumerate(y[i, 1:]) if j != -100]
        expected = .75*replay + .25*(intent - torch.stack(observed).mean())
        torch.testing.assert_close(loss((logits, links), teacher, y), expected)

    def fixture(self):
        import torch
        from owner_reader import CLASSES
        from scope_reader import Detailed, FLAGS
        parent = Detailed({"holds": 3, "rejects": 4, "thinks": 5}, "full").eval()
        direct = [CLASSES.index((act, "individual", "direct")) for act in ("assert", "deny", "uncertain")]
        reported = [*FLAGS, CLASSES.index(("deny", "individual", "attributed"))]
        # Two replay examples followed by one complete eight-turn contrast group.
        ids = torch.tensor([[1, i, 1, 2, 1, 0] for i in (3, 4, 3, 4, 5)]
                           + [[1, i, 1, 1, 2, 1] for i in (3, 5, 3, 5, 4)])
        targets = torch.tensor([[-100]*6]*2 + [[i, 2, 4, 3, 0, -100] for i in direct]
                               + [[i, 3, 5, 4, 2, 0] for i in reported])
        return parent, (ids, torch.zeros_like(ids), torch.zeros_like(ids), targets), direct

    def test_adamw_changes_only_three_direct_rows_in_isolated_reader(self):
        import torch
        from train_stance_transfer import fit
        parent, tensors, direct = self.fixture()
        before = deepcopy(parent.state_dict())
        net = fit(parent, "isolated", 11, tensors, count=2, groups=1, steps=2)
        self.assertFalse(net.training)
        self.assertFalse(parent.training)
        self.assertTrue(all(p.requires_grad and p.grad is None for p in parent.parameters()))
        changed = 0
        for key, old in before.items():
            with self.subTest(key=key):
                self.assertTrue(torch.equal(parent.state_dict()[key], old))
                new = net.state_dict()[key]
                if key in ("intent.2.weight", "intent.2.bias"):
                    changed += torch.count_nonzero(old[direct] != new[direct]).item()
                    frozen = [i for i in range(len(old)) if i not in direct]
                    old, new = old[frozen], new[frozen]
                self.assertTrue(torch.equal(old.view(torch.uint8), new.view(torch.uint8)))
        self.assertEqual(changed, 195)

    def test_distillation_also_updates_encoder_and_pointers_on_a_separate_copy(self):
        import torch
        from train_stance_transfer import fit
        parent, tensors, _ = self.fixture()
        before = deepcopy(parent.state_dict())
        net = fit(parent, "distilled", 11, tensors, count=2, groups=1, steps=1)
        self.assertFalse(net.training)
        for key, old in before.items():
            self.assertTrue(torch.equal(parent.state_dict()[key], old), key)
        for layer in (net.emb, net.gru, net.pointer, net.intent):
            self.assertTrue(any(p.grad is not None and p.grad.abs().sum() > 0 for p in layer.parameters()))
        for key in ("emb.weight", "gru.weight_ih_l0", "pointer.2.weight", "intent.2.weight"):
            self.assertFalse(torch.equal(net.state_dict()[key], before[key]), key)

    def test_isolation_rejects_changed_encoder_pointer_and_protected_rows(self):
        from train_stance_transfer import verify_isolation
        parent, _, _ = self.fixture()
        for key in ("emb.weight", "pointer.2.weight", "intent.2.weight", "intent.2.bias"):
            with self.subTest(key=key):
                bad = deepcopy(parent)
                bad.state_dict()[key][0] += 1
                with self.assertRaisesRegex(AssertionError, "Unexpected change"):
                    verify_isolation(parent, bad)

    def test_unknown_arm_and_nonfinite_weights_are_rejected(self):
        from train_stance_transfer import fit
        parent, tensors, _ = self.fixture()
        with self.assertRaisesRegex(ValueError, "Unknown adaptation"):
            fit(parent, "balanced", 11, tensors, 2, 1, steps=0)
        parent.state_dict()["emb.weight"][0, 0] = float("inf")
        with self.assertRaisesRegex(ValueError, "Nonfinite"):
            fit(parent, "distilled", 11, tensors, 2, 1, steps=0)

    def test_signed_zero_on_a_frozen_row_is_not_byte_identical(self):
        from train_stance_transfer import verify_isolation
        parent, _, _ = self.fixture()
        changed = deepcopy(parent)
        changed.state_dict()["emb.weight"][0, 0] = -0.0
        with self.assertRaisesRegex(AssertionError, "Unexpected change"):
            verify_isolation(parent, changed)

    def test_supplied_reference_does_not_change_the_live_reader(self):
        import owned
        import owner_trial
        import stance_trial
        from stance_transfer import reference
        line = "I am positive that Jo's dax holds 5 beads."
        original = owned.request
        self.assertIsNone(original(line))
        with reference():
            self.assertEqual(owned.request(line).quantities[0][1], 5)
            self.assertEqual(owner_trial.request(line), stance_trial.request(line))
        for fn in (owned.request, owner_trial.request, stance_trial.request):
            self.assertIs(fn, original)
            self.assertIsNone(fn(line))
