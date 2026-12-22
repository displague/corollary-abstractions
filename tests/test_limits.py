"""Replacement boundary and offline smoke checks for the capacity study."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Proposal, Store
from dialogue import Chat
from object_roles import Reading, Report, read_turn, register
from reader_registry import Registry


class RegistryTests(unittest.TestCase):
    def test_opt_in_only(self):
        registry = Registry()
        register(registry, Path("."))
        for arm in ("limits-ordered", "limits-bag"):
            binding = registry.bind("objects", 1, name=arm)
            self.assertEqual(binding.name, arm)
            self.assertTrue(binding.requires_approval)
        self.assertEqual(registry.active("objects"), "checked")
        self.assertFalse(registry.bind("objects", 1).requires_approval)

    def test_missing_or_failing_gate_cannot_authorize_fallback(self):
        base = Mock()
        base.classify.return_value = Proposal("define", 0, 3, 2)
        text = "vek fits 6 pins"
        for fail in ("load", "classify", "abstain", "authorize"):
            with self.subTest(fail=fail):
                model = Mock()
                factory = Mock(return_value=model)
                if fail == "load":
                    factory.side_effect = FileNotFoundError()
                elif fail == "classify":
                    model.classify.side_effect = RuntimeError()
                else:
                    model.classify.return_value = Reading("fallback", ()) if fail == "authorize" else None
                reg = Registry()
                reg.register("objects", 1, "shadow", factory, requires_approval=True)
                store = Store(base, object_binding=reg.bind("objects", 1))
                store.reply(text)
                self.assertEqual(bool(store.records), fail == "authorize")


@unittest.skipUnless(find_spec("torch"), "requires torch")
class ScopeTests(unittest.TestCase):
    def setUp(self):
        from limit_reader import Combine
        self.replay = Mock()
        self.readers = [Mock() for _ in range(3)]
        for reader in self.readers:
            reader.predict.return_value = "capacity"
        self.reader = Combine(self.replay, self.readers)
        self.turn = read_turn("vek fits 6 pins")
        self.valid = Reading("define", ("name", "none", "capacity", "unit"))
        self.replay.classify.return_value = self.valid

    def test_unsupported_majority_blocks_both_readers_and_fallback(self):
        self.readers[0].predict.return_value = "observed"
        self.readers[1].predict.return_value = "deny"
        self.assertEqual(self.reader.classify(self.turn), Reading("pass", ()))
        self.replay.classify.assert_not_called()
        self.replay.inventory.classify.assert_not_called()

    def test_valid_replay_has_precedence(self):
        self.readers[1].predict.return_value = "report"
        self.assertEqual(self.reader.classify(self.turn), self.valid)
        self.replay.inventory.classify.assert_not_called()

    def test_throwing_voter_does_not_let_legacy_definition_through(self):
        self.readers[0].predict.side_effect = RuntimeError()
        reg = Registry()
        reg.register("objects", 1, "shadow", lambda: self.reader, requires_approval=True)
        base = Mock()
        base.classify.return_value = Proposal("define", 0, 3, 2)
        store = Store(base, object_binding=reg.bind("objects", 1))
        store.reply("vek fits 6 pins")
        self.readers[0].predict.assert_called_once()
        self.assertFalse(store.records)

    def test_invalid_slots_defer_to_checked(self):
        self.replay.classify.return_value = Reading("define", ("unit", "name", "capacity", "none"))
        self.replay.inventory.classify.return_value = self.valid
        self.assertEqual(self.reader.classify(self.turn), self.valid)
        self.replay.inventory.classify.assert_called_once_with(self.turn)

    def test_no_reader_can_supply_a_missing_address(self):
        self.replay.classify.return_value = Reading("clarify", ())
        self.replay.inventory.classify.return_value = None
        self.assertEqual(self.reader.classify(self.turn), Reading("clarify", ()))

    def test_inventory_cannot_be_vetoed_by_scope(self):
        report = Report(("veks",), (), "veks", "pins")
        self.assertIs(self.reader.classify(report), self.replay.inventory.classify.return_value)
        self.replay.classify.assert_not_called()
        for reader in self.readers:
            reader.predict.assert_not_called()

    def test_linear_baseline_is_permutation_invariant(self):
        import torch
        from limit_reader import Reader, encode
        vocab = {"fits": 3}
        x, _ = encode(self.turn.tokens, vocab)
        y, _ = encode(("dorn", "fits", "four", "beans"), vocab)
        self.assertEqual(x, y)
        net = Reader(vocab, "bag")
        a, b = net(torch.tensor([x, x[::-1]]))
        torch.testing.assert_close(a, b)


ROOT = Path(__file__).resolve().parents[1]/"experiments"/"results"
FILES = [ROOT/folder/f"{arm}-{seed}.pt"
         for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"),
                             ("object-readers", "bound"), ("object-readers", "veto"),
                             ("intro-replay", "ordered"), ("claim-pairs", "marked"),
                             ("limits", "ordered"))
         for seed in (11, 23, 47)]


@unittest.skipUnless(find_spec("torch") and all(p.is_file() for p in FILES), "local checkpoints")
class LiveTests(unittest.TestCase):
    def test_observation_does_not_teach_but_limit_does(self):
        import claims
        import concepts
        import relations
        for name in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(name, side_effect=AssertionError(name)))
        registry = Registry()
        concepts.register(registry, ROOT)
        relations.register(registry, ROOT)
        claims.register(registry, ROOT)
        register(registry, ROOT, default="limits-ordered")
        chat = Chat(concepts=True, registry=registry)
        self.assertIsNotNone(chat.concepts.objects.load())
        chat.reply("I can see six carrots inside that vemlud.")
        self.assertFalse(chat.concepts.records)
        chat.reply("A mivlet is a box that holds six beads.")
        self.assertEqual(chat.concepts.records["mivlet"].capacity, 6)
        chat.reply("A mivlet is a tork when it isn't full.")
        chat.reply("My mivlets hold 0, 6 and 3 beads.")
        self.assertEqual(chat.concepts.relations.last[0].matches, (1, 3))
        chat.reply("My mivlets hold 6, 2 and 6 beads.")
        self.assertEqual(chat.concepts.relations.last[0].matches, (2,))
