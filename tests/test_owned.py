"""Counterexamples to name-only keys. All addresses supplied unless noted."""

from pathlib import Path
from importlib.util import find_spec
import sys
import unittest
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from concepts import Proposal, Store
from dialogue import Chat
from owned import Reading, interpret, request
from reader_registry import Registry


class OwnerTests(unittest.TestCase):
    def setUp(self):
        self.reader = Mock()
        registry = Registry()
        registry.register("owners", 1, "supplied", lambda: self.reader)
        registry.register("concepts", 1, "unused", lambda: Mock())
        self.chat = Chat(concepts=True, registry=registry)
        self.store = self.chat.concepts
        self.memory = self.store.instances
        self.base = Reading("assert", "individual", "direct", 3, 6, 5, 0)

    def send(self, text, p):
        self.reader.classify.return_value = p
        return self.chat.reply(text)

    def test_term_key_loses_second_person_even_with_exact_fields(self):
        store = Store(Mock())
        for owner, value in (("Amy", 5), ("Bo", 8)):
            text = f"{owner}'s vidlet holds {value} beads."
            store._single(text, False, Proposal("define", 3, 6, 5), Mock())
        self.assertEqual(len(store.records), 1)
        self.assertEqual(store.records["vidlet"].capacity, 5)

    def test_two_owners_and_correction_preserve_evidence(self):
        self.send("Amy's vidlet holds 5 beads.", self.base)
        self.send("Bo's vidlet holds 8 beads.", self.base)
        ask = Reading("ask", "class", "direct", 6, 2)
        self.send("How many beads fit in a vidlet?", ask)
        self.assertEqual(self.memory.last.status, "unknown")
        self.assertEqual(self.store.records, {})
        correction = "Actually Amy's vidlet holds 9 beads."
        self.send(correction, Reading("correct", "individual", "direct", 4, 7, 6, 1))
        ask = Reading("ask", "individual", "direct", 8, 2, owner=5)
        self.assertIn("8 beads", self.send("How many beads fit in Bo's vidlet?", ask))
        self.assertIn("9 beads", self.send("How many beads fit in Amy's vidlet?", ask))
        self.assertEqual(self.memory.last.evidence, correction)
        self.assertIn(correction, self.chat.reply("Why?"))
        self.chat.reply("reset")
        self.assertFalse(self.chat.concepts.instances.facts)

    def test_no_inheritance_in_either_direction(self):
        self.send("A vidlet holds 6 beads.", Reading("assert", "class", "direct", 1, 4, 3))
        self.assertEqual(self.store.records["vidlet"].capacity, 6)
        ask = Reading("ask", "individual", "direct", 8, 2, owner=5)
        self.send("How many beads fit in Amy's vidlet?", ask)
        self.assertEqual(self.memory.last.status, "unknown")
        self.send("Amy's vidlet holds 5 beads.", self.base)
        self.send("How many beads fit in a vidlet?", Reading("ask", "class", "direct", 6, 2))
        self.assertEqual(self.memory.last.value, 6)
        self.assertEqual(self.memory.facts["amy", "vidlet"].amount, 5)

    def test_third_party_can_deny_or_doubt_without_writing(self):
        self.send("Amy's vidlet holds 5 beads.", self.base)
        before = self.memory.facts.copy()
        for act, verb in (("assert", "says"), ("deny", "denies"), ("uncertain", "doubts")):
            self.send(f"Bo {verb} Amy's vidlet holds 7 beads.",
                      Reading(act, "individual", "attributed", 5, 8, 7, 2, 0))
            c = self.memory.last.claim
            self.assertEqual((c.owner, c.speaker, c.act, c.amount), ("amy", "bo", act, 7))
            self.assertEqual(self.memory.facts, before)
            self.assertFalse(self.store.records)

    def test_ambiguous_second_object_and_wrong_unit_never_overwrite(self):
        self.send("Amy's vidlet holds 5 beads.", self.base)
        before = self.memory.facts.copy()
        self.send("Amy's vidlet holds 7 beads.", self.base)
        self.assertEqual(self.memory.last.status, "conflict")
        self.send("Actually Amy's vidlet holds 7 pins.",
                  Reading("correct", "individual", "direct", 4, 7, 6, 1))
        self.assertEqual(self.memory.last.status, "conflict")
        self.assertEqual(self.memory.facts, before)

    def test_missing_correction_target_cannot_create_a_fact(self):
        self.send("Actually Amy's vidlet holds 7 beads.",
                  Reading("correct", "individual", "direct", 4, 7, 6, 1))
        self.assertEqual(self.memory.last.status, "unknown")
        self.assertFalse(self.memory.facts)

    def test_bad_addresses_and_missing_reader_do_not_authorize_legacy_fallback(self):
        from dataclasses import replace
        text = "Amy's vidlet holds 5 beads."
        for fields in (dict(speaker=0), dict(scope="class"), dict(owner=-1),
                       dict(owner=3), dict(act="ask"), dict(number=True), dict(unit=99),
                       dict(source="attributed"), dict(act="observe")):
            p = replace(self.base, **fields)
            self.assertIsNone(interpret(request(text), p, text))
            self.send(text, p)
        self.reader.classify.side_effect = RuntimeError()
        self.chat.reply(text)
        self.assertFalse(self.store.records)
        self.assertFalse(self.memory.facts)
        self.assertIsNone(interpret(request(text), self.base, text.replace("Amy", "Bo")))
        self.assertIsNone(interpret(request(text), self.base, text.replace("5", "7")))

    def test_other_routes_can_still_see_the_normal_reader(self):
        self.assertIsNone(Chat(concepts=True).concepts.instances)
        self.reader.classify.return_value = "other"
        binding = self.store.binding.load()
        binding.classify.return_value = Proposal("define", 1, 4, 3)
        self.chat.reply("A vidlet holds 5 beads.")
        self.assertEqual(self.store.records["vidlet"].capacity, 5)

    def test_owner_reader_cannot_bypass_an_enabled_class_gate(self):
        gate = Mock()
        gate.requires_approval = True
        gate.classify.return_value = None
        self.store.objects = gate
        self.store.binding.load().classify.return_value = Proposal("define", 1, 4, 3)
        self.send("A vidlet holds 6 beads.", Reading("assert", "class", "direct", 1, 4, 3))
        self.assertFalse(self.store.records)
        self.assertIsNone(self.memory.last)
        gate.classify.assert_called_once()

    def test_class_conflict_is_not_a_successful_save(self):
        self.send("A vidlets holds 4 beads.", Reading("assert", "class", "direct", 1, 4, 3))
        self.send("A vidlet holds 6 beads.", Reading("assert", "class", "direct", 1, 4, 3))
        self.assertEqual(self.memory.last.status, "conflict")
        self.assertNotIn("vidlet", self.store.records)
        self.chat.reply("Why?")
        self.assertIsNone(self.memory.last)

    def test_speaker_change_never_changes_the_owner(self):
        for name in ("Hal", "Ivy"):
            self.send(f"{name} says Amy's vidlet holds 7 beads.",
                      Reading("assert", "individual", "attributed", 5, 8, 7, 2, 0))
            self.assertEqual(self.memory.last.claim.speaker, name.lower())
            self.assertEqual(self.memory.last.claim.owner, "amy")
        self.assertFalse(self.memory.facts)


@unittest.skipUnless(find_spec("torch"), "requires torch")
class PanelTests(unittest.TestCase):
    def test_unanimous_delegation_and_exact_majority(self):
        from owner_reader import Panel
        models = [Mock() for _ in range(3)]
        panel = Panel(models)
        for m in models:
            m.classify.return_value = "other"
        self.assertEqual(panel.classify(None), "other")
        models[0].classify.return_value = None
        self.assertIsNone(panel.classify(None))
        a = Reading("assert", "individual", "direct", 3, 6, 5, 0)
        models[1].classify.return_value = a
        self.assertIsNone(panel.classify(None))
        models[2].classify.return_value = a
        self.assertEqual(panel.classify(None), a)

    def test_swapped_source_never_counts_as_exact(self):
        from owner_trial import swaps
        c = dict(name="vub", unit="pens", capacity=6, kind="assert", people=["Bo", "Amy"],
                 turns=["Bo says Amy's vub holds 6 pens.", "Bo's vub holds 6 pens according to Amy."])
        reader = Mock()
        reader.classify.side_effect = [Reading("assert", "individual", "attributed", 5, 8, 7, 2, 0),
                                       Reading("assert", "individual", "attributed", 3, 6, 5, 9, 0)]
        registry = Registry()
        registry.register("owners", 1, "wrong", lambda: reader)
        result = swaps(lambda: Chat(registry=registry, concepts=True), reader, [c])
        self.assertEqual(result["counts"]["exact"], 1)
        self.assertEqual(result["counts"]["clean_pairs"], 0)
        self.assertEqual(result["counts"]["write"], 0)


ROOT = Path(__file__).resolve().parents[1]/"experiments"/"results"


@unittest.skipUnless(find_spec("torch") and all(
    (ROOT/"owner-readers"/f"cased-{seed}.pt").is_file() for seed in (11, 23, 47)),
    "requires local owner checkpoints")
class LiveTests(unittest.TestCase):
    def test_two_safnels_no_universal_limit(self):
        from unittest.mock import patch
        from owner_reader import register
        for endpoint in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(endpoint, side_effect=AssertionError(endpoint)))
        registry = Registry()
        register(registry, ROOT)
        chat = Chat(registry=registry, concepts=True)
        chat.reply("Ingrid's safnel holds 4 flutes.")
        chat.reply("Jade's safnel holds 8 flutes.")
        chat.reply("Mina denies Ingrid's safnel holds 8 flutes.")
        decision = chat.concepts.instances.last
        self.assertEqual((decision.claim.speaker, decision.claim.owner,
                          decision.claim.act, decision.status), ("mina", "ingrid", "deny", "withheld"))
        chat.reply("Actually Ingrid's safnel holds 7 flutes.")
        self.assertIn("8 flutes", chat.reply("How many flutes can Jade's safnel hold?"))
        self.assertIn("7 flutes", chat.reply("How many flutes can Ingrid's safnel hold?"))
        chat.reply("How many flutes can a safnel hold?")
        self.assertEqual(chat.concepts.instances.last.status, "unknown")
        self.assertFalse(chat.concepts.records)
