"""Regression tests for projection, scope and frozen chat behavior."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Proposal, Record, Store
from dialogue import Chat
from object_roles import Reading, Report, read_turn, register
from reader_registry import Registry


class RegistrationTests(unittest.TestCase):
    def test_opt_in_only_and_failure_cannot_teach(self):
        registry = Registry()
        register(registry, Path("absent-focus-weights"))
        self.assertEqual(registry.active("objects"), "checked")
        binding = registry.bind("objects", 1, name="focus")
        self.assertTrue(binding.requires_approval)
        self.assertIsNone(binding.load())
        base = Mock()
        base.classify.return_value = Proposal("define", 0, 3, 2)
        store = Store(base, object_binding=binding)
        store.reply("vek fits 6 pins")
        self.assertFalse(store.records)


@unittest.skipUnless(find_spec("torch"), "requires torch")
class FocusTests(unittest.TestCase):
    def setUp(self):
        from focus_reader import Focus, Focused
        self.text = "Maybe the shell is green. A vek holds 6 pins."
        self.turn = read_turn(self.text)
        self.heads = [Mock() for _ in range(3)]
        for m in self.heads:
            m.predict.return_value = Focus("capacity", 6, 12)
        self.downstream = Mock()
        self.downstream.classify.return_value = Reading(
            "define", ("none", "name", "none", "capacity", "unit", "none"))
        self.reader = Focused(self.downstream, self.heads)

    def test_project_back_to_original_addresses_and_evidence(self):
        reg = Registry()
        reg.register("objects", 1, "focus", lambda: self.reader, requires_approval=True)
        store = Store(Mock(), object_binding=reg.bind("objects", 1))
        store.reply(self.text)
        self.downstream.classify.assert_called_once_with(read_turn("A vek holds 6 pins."))
        self.assertEqual(store.records, {"vek": Record("vek", "pins", 6, self.text)})

    def test_fragment_cannot_grant_full_fallback(self):
        self.downstream.classify.return_value = Reading("fallback", ())
        self.assertEqual(self.reader.classify(self.turn), Reading("pass", ()))
        self.downstream.classify.return_value = Reading("clarify", ())
        self.assertEqual(self.reader.classify(self.turn), Reading("clarify", ()))

    def test_an_amount_cannot_be_clipped_or_shifted(self):
        from focus_reader import covers, project, selected
        turn = read_turn("A vek fits 6 pins but I want 9 pens.")
        self.assertFalse(covers(turn, 0, 5))
        self.assertFalse(covers(turn, 5, 11))
        with self.assertRaises(ValueError):
            selected(turn, 0, 5)
        self.assertEqual(project(turn, self.downstream, 0, 5), Reading("pass", ()))
        self.downstream.classify.assert_not_called()
        self.assertEqual(selected(self.turn, 6, 12).quantities, ((3, 6),))

    def test_boundary_disagreement_keeps_full_turn(self):
        from focus_reader import Focus
        for i, m in enumerate(self.heads):
            m.predict.return_value = Focus("capacity", i, 12)
        self.reader.classify(self.turn)
        self.downstream.classify.assert_called_once_with(self.turn)

    def test_no_majority_for_capacity_cannot_teach(self):
        from focus_reader import Focus
        self.heads[0].predict.return_value = Focus("deny", 6, 12)
        self.heads[1].predict.return_value = Focus("report", 6, 12)
        self.assertEqual(self.reader.classify(self.turn), Reading("pass", ()))
        self.downstream.classify.assert_not_called()

    def test_inventory_never_cropped(self):
        report = Report(("veks",), (), "veks", "pins")
        self.assertIs(self.reader.classify(report), self.downstream.classify.return_value)
        self.downstream.classify.assert_called_once_with(report)
        for m in self.heads:
            m.predict.assert_not_called()

    def test_annotated_spans_must_be_unambiguous(self):
        from focus_trial import bounds
        self.assertEqual(bounds(self.turn.tokens, "A vek holds 6 pins."), (6, 12))
        for s in ("vek takes", "."):
            with self.assertRaises(ValueError):
                bounds(self.turn.tokens, s)


ROOT = Path(__file__).resolve().parents[1]/"experiments"/"results"
FILES = [ROOT/folder/f"{arm}-{seed}.pt"
         for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"),
                             ("object-readers", "bound"), ("object-readers", "veto"),
                             ("intro-replay", "ordered"), ("claim-pairs", "marked"),
                             ("limits", "ordered"), ("focus", "focus"))
         for seed in (11, 23, 47)]


@unittest.skipUnless(find_spec("torch") and all(p.is_file() for p in FILES), "local checkpoints")
class LiveTests(unittest.TestCase):
    def test_frozen_real_reader(self):
        import claims
        import concepts
        import relations
        for name in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(name, side_effect=AssertionError(name)))
        registry = Registry()
        concepts.register(registry, ROOT)
        relations.register(registry, ROOT)
        claims.register(registry, ROOT)
        register(registry, ROOT, default="focus")
        chat = Chat(concepts=True, registry=registry)
        self.assertIsNotNone(chat.concepts.objects.load())
        chat.reply("I can see six carrots inside that vemlud.")
        self.assertFalse(chat.concepts.records)
        text = "In my game, a ranvik holds exactly 5 lemons. Perhaps the lid is yellow."
        chat.reply(text)
        self.assertEqual(chat.concepts.records["ranvik"], Record("ranvik", "lemons", 5, text))
        chat.reply("A ranvik is a fev when it isn't full.")
        chat.reply("My ranviks hold 0, 5 and 3 lemons.")
        self.assertEqual(chat.concepts.relations.last[0].matches, (1, 3))
        chat.reply("My ranviks hold 5, 1 and 5 lemons.")
        self.assertEqual(chat.concepts.relations.last[0].matches, (2,))
        other = Chat(concepts=True, registry=registry)
        other.reply("Perhaps a ranvik holds exactly 5 lemons. In my game, the lid is yellow.")
        self.assertFalse(other.concepts.records)
