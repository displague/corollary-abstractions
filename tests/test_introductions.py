"""Exercise the optional definition reader without phrase matching."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Record
from dialogue import Chat
from object_roles import Reading, Report, register
from reader_registry import Registry


class IntroductionTests(unittest.TestCase):
    def test_experiment_registration_does_not_change_default(self):
        registry = Registry()
        register(registry, Path("."))
        self.assertEqual(registry.active("objects"), "checked")
        for arm in ("intro", "intro-majority", "intro-pool"):
            self.assertEqual(registry.bind("objects", 1, name=arm).name, arm)
        with self.assertRaises(ValueError):
            register(Registry(), Path("."), default="missing")

    def test_clarification_cannot_mutate_even_after_a_prior_record(self):
        registry = Registry()
        reader = Mock()
        reader.classify.return_value = Reading("clarify", ())
        registry.register("objects", 1, "clarifier", lambda: reader)
        registry.register("relations", 1, "empty", lambda: Mock(classify=Mock(return_value=None)))
        chat = Chat(concepts=True, registry=registry)
        store = chat.concepts
        store.records["kev"] = Record("kev", "beans", 5, "earlier")
        store.active = "kev"
        before = dict(store.records)
        answer = chat.reply("A vek fits 6 pins.")
        self.assertIn("capacity", answer)
        self.assertEqual(store.records, before)
        # A new subject clears the former focus while leaving its record intact.
        self.assertIsNone(store.active)
        self.assertFalse(store.relations.rules)
        self.assertFalse(store.relations.inventory)
        chat.reply("yes")
        self.assertEqual(store.records, before)


@unittest.skipUnless(find_spec("torch"), "requires torch")
class DecisionTests(unittest.TestCase):
    def test_majority_requires_complete_matching_roles(self):
        from intro_reader import decision
        a = Reading("define", ("name", "unit", "capacity"))
        b = Reading("define", ("unit", "name", "capacity"))
        uncertain = Reading("clarify", ())
        for votes in ([a, a, b], [a, a, None], [uncertain, a, a]):
            self.assertEqual(decision(votes, 2), a)
            self.assertEqual(decision(votes, 3), uncertain)
        self.assertEqual(decision([a, b, None], 2), uncertain)
        self.assertEqual(decision([a, b, uncertain], 2), uncertain)
        self.assertEqual(decision([None, a, None], 2).action, "pass")
        self.assertEqual(decision([a, a, a], 3), a)

    def test_inventory_bypasses_definition_reader(self):
        from intro_reader import Introductions
        inventory, model = Mock(), Mock()
        reader = Introductions(inventory, [model])
        report = Report(("veks",), (), "veks", "pins")
        self.assertIs(reader.classify(report), inventory.classify.return_value)
        inventory.classify.assert_called_once_with(report)
        model.classify.assert_not_called()

    def test_repeated_tokens_keep_identity_even_when_unknown(self):
        from intro_reader import encode
        x, _, repeated = encode(("vek", "wup", "vek"), {})
        self.assertEqual(x[:3], [1, 1, 1])
        self.assertEqual(repeated[:3], [1, 0, 1])


ROOT = Path(__file__).resolve().parents[1]/"experiments"/"results"
FILES = [ROOT/folder/f"{arm}-{seed}.pt"
         for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"),
                             ("object-readers", "bound"), ("object-readers", "veto"),
                             ("intro-replay", "ordered"), ("claim-pairs", "marked"))
         for seed in (11, 23, 47)]


@unittest.skipUnless(find_spec("torch") and all(p.is_file() for p in FILES), "local checkpoints")
class OfflineIntroTests(unittest.TestCase):
    def test_offline_rule_and_changed_inventory(self):
        import claims
        import concepts
        import relations
        for name in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(name, side_effect=AssertionError(name)))
        registry = Registry()
        concepts.register(registry, ROOT)
        relations.register(registry, ROOT)
        claims.register(registry, ROOT)
        register(registry, ROOT, default="intro-replay")
        chat = Chat(concepts=True, registry=registry)
        chat.reply("A mivlet is a box that holds six beads.")
        self.assertEqual(chat.concepts.records["mivlet"].capacity, 6)
        chat.reply("Ida told Leo a full mivlet is a tork.")
        self.assertFalse(chat.concepts.relations.rules)
        chat.reply("A mivlet is a tork when it isn't full.")
        chat.reply("My mivlets hold 0, 6 and 3 beads.")
        self.assertEqual(chat.concepts.relations.last[0].matches, (1, 3))
        chat.reply("My mivlets hold 6, 2 and 6 beads.")
        self.assertEqual(chat.concepts.relations.last[0].matches, (2,))
