"""Check rule storage and attribution on supplied claims and in offline chat."""

from copy import deepcopy
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from claims import Claim, Request, review
from concepts import Record
from relation_types import Parse, read
from relations import Relations, Rule


class ClaimTests(unittest.TestCase):
    def setUp(self):
        self.records = {
            "vek": Record("vek", "pins", 4, "A vek fits four pins."),
            "taf": Record("taf", "keys", 5, "A taf fits five keys."),
        }
        self.relations = Relations(None)

    def apply(self, text, proposal, *, name="vek", unit="pins"):
        line = read(text)
        turn = Request(line.tokens, line.quantities, name, unit)
        return review(self.records, self.relations, turn, proposal, text)

    def snapshot(self):
        return deepcopy((self.records, self.relations.rules, self.relations.inventory))

    def unchanged(self, text, proposal, **kwargs):
        before = self.snapshot()
        response = self.apply(text, proposal, **kwargs)
        self.assertEqual(self.snapshot(), before)
        return response

    def seed(self):
        text = "A full vek is a nim."
        self.apply(text, Claim("assert", Parse("full", 2, 5)))
        self.assertEqual(self.relations.rules["nim"], Rule("vek", "nim", "full", None, text))
        report = "Veks hold 0, 4 and 3 pins."
        self.relations.accept(self.records, read(report), Parse("observe", 0, 7), report)
        self.assertEqual(self.relations.inventory["vek"].values, (0, 4, 3))

    def test_only_an_assertion_installs_the_proposed_rule(self):
        text = "A vek holding at least 3 pins is a lop."
        rule = Parse("ge", 1, 9, 5, 6)
        for kind in ("ask", "deny", "uncertain", "assistant"):
            with self.subTest(kind=kind):
                self.assertIsNotNone(self.unchanged(text, Claim(kind, rule)))
                self.assertEqual(self.relations.claim.kind, kind)
                self.assertEqual(self.relations.claim.who, "assistant" if kind == "assistant" else "user")
        self.assertIsNone(self.unchanged(text, Claim("other", rule)))
        self.assertIsNone(self.relations.claim)
        self.seed()
        self.assertIsNotNone(self.apply(text, Claim("assert", rule)))
        self.assertEqual(self.relations.rules["lop"], Rule("vek", "lop", "ge", 3, text))
        verdict, = self.relations.last
        self.assertEqual(verdict.values, (0, 4, 3))
        self.assertEqual(verdict.matches, (2, 3))

    def test_unknown_source_neither_creates_a_rule_nor_names_a_speaker(self):
        text = "A note says a full vek is a lop."
        p = Parse("full", 5, 8)
        response = self.unchanged(text, Claim("unattributed", p))
        self.assertIsNotNone(response)
        self.assertEqual(self.relations.claim.who, "unknown")
        self.assertIsNone(self.unchanged(text, Claim("unattributed", p, 1)))

    def test_negating_the_condition_differs_from_denying_the_claim(self):
        self.seed()
        text = "A vek is a lop when it isn't full."
        rule = Parse("not_full", 1, 4)
        self.unchanged(text, Claim("deny", rule))
        self.apply(text, Claim("assert", rule))
        self.assertEqual(self.relations.last[0].matches, (1, 3))
        self.assertEqual(self.relations.rules["lop"].op, "not_full")
        self.unchanged(text, Claim("deny", rule))

    def test_a_conflicting_rule_does_not_overwrite_the_original(self):
        self.seed()
        text = "A nim is an empty vek."
        for kind in ("ask", "uncertain", "deny", "assistant", "assert"):
            with self.subTest(kind=kind):
                self.unchanged(text, Claim(kind, Parse("empty", 5, 1)))
        self.unchanged("Ida says an empty vek is a nim.", Claim("report", Parse("empty", 4, 7), 0))

    def test_asking_about_a_rule_compares_to_its_original_source(self):
        self.seed()
        results = []
        for contrast in ("full", "empty"):
            text = f"Is a {contrast} vek a nim?"
            answer, basis = self.unchanged(text, Claim("ask", Parse(contrast, 3, 5)))
            self.assertIn(self.relations.rules["nim"].source, basis)
            results.append(answer)
        self.assertNotEqual(*results)

    def test_quantity_requires_a_unit_and_label_cannot_alias_it(self):
        text = "A vek with three keys is a lop."
        self.assertIsNone(self.unchanged(text, Claim("assert", Parse("eq", 1, 7, 3))))
        for unit in (-1, 5):
            self.assertIsNone(self.unchanged("A full vek is a pin.",
                                             Claim("assert", Parse("full", 2, 5, -1, unit))))

    def test_singular_unit_matches_only_its_record(self):
        rule = Claim("assert", Parse("eq", 1, 7, 3, 4))
        self.unchanged("A vek with one key is a lop.", rule)
        text = "A vek with one pin is a lop."
        self.apply(text, rule)
        self.assertEqual(self.relations.rules["lop"], Rule("vek", "lop", "eq", 1, text))

    def test_attribution_follows_the_speaker_address_in_either_voice(self):
        self.seed()
        for text, speaker, source, target, person in (
            ("Ida told Leo a full vek is a lop.", 0, 5, 8, "ida"),
            ("Ida was told by Leo a full vek is a lop.", 4, 7, 10, "leo"),
        ):
            with self.subTest(text=text):
                result = self.unchanged(text, Claim("report", Parse("full", source, target), speaker))
                self.assertIsNotNone(result)
                answer, basis = result
                self.assertIn(person, answer.casefold())
                self.assertEqual(self.relations.claim.who, person)
                self.assertTrue(basis)

    def test_bad_speaker_addresses_cannot_attribute_an_entity_or_store_a_rule(self):
        self.seed()
        text = "Ida says a vek with 3 pins is a lop."
        rule = Parse("eq", 3, 9, 5, 6)
        for speaker in (-2, -1, 3, 5, 6, 9, 10, 11, 999, False, None, "0", 0.0):
            with self.subTest(speaker=speaker):
                self.assertIsNone(self.unchanged(text, Claim("report", rule, speaker)))
        for name in ("Vek", "Lop"):
            with self.subTest(name=name):
                self.assertIsNone(self.unchanged(text.replace("Ida", name), Claim("report", rule, 0)))
        self.unchanged(text, Claim("assert", rule, 0))

    def test_invalid_predicates_and_targets_never_write(self):
        self.seed()
        text = "A full vek is a lop."
        for rule in (
            None, "full", Parse("unknown", 2, 5), Parse("pass"), Parse("ask", 2, 5),
            Parse("full", True, 5), Parse("full", -1, 5), Parse("full", 5, 2),
            Parse("full", 2, -1), Parse("full", 2, 2), Parse("full", 2, 6),
            Parse("full", 2, 7), Parse("full", 2, None), Parse("full", 2, 5, 8),
            Parse("ge", 2, 5), Parse("full", 2, 5, unit=100),
        ):
            with self.subTest(rule=rule):
                self.unchanged(text, Claim("assert", rule))
        for label in ("taf", "tafs", "pins", "veks", "nims"):
            with self.subTest(label=label):
                self.unchanged(f"A full vek is a {label}.", Claim("assert", Parse("full", 2, 5)))
        self.unchanged("A vek with 3 keys is a lop.", Claim("assert", Parse("eq", 1, 7, 3, 4)))

    def test_invalid_claim_types_and_stale_references(self):
        self.seed()
        text = "A full vek is a lop."
        rule = Parse("full", 2, 5)
        for proposal in (None, False, rule, "assert", Claim(None, rule), Claim("unknown", rule)):
            with self.subTest(proposal=proposal):
                self.unchanged(text, proposal)
        self.unchanged(text, Claim("assert", rule), name="taf", unit="keys")
        self.unchanged(text, Claim("assert", rule), unit="keys")

    def test_an_observation_cannot_arrive_as_a_rule(self):
        self.seed()
        text = "Veks hold 1, 2 pins."
        for kind in ("assert", "ask", "deny", "uncertain", "assistant"):
            with self.subTest(kind=kind):
                self.unchanged(text, Claim(kind, Parse("observe", 0, 5)))


@unittest.skipUnless(find_spec("torch"), "requires torch")
class SpeakerVoteTests(unittest.TestCase):
    def setUp(self):
        from claim_reader import Agreement
        self.panel = Agreement.__new__(Agreement)
        self.p = Parse("full", 7, 10)
        self.missing = Claim("report", self.p)
        self.named = Claim("report", self.p, 4)
        self.panel.models = [Mock() for _ in range(3)]
        for net in self.panel.models:
            net.classify.return_value = self.named

    def test_full_agreement_with_at_least_one_original_vote(self):
        self.assertEqual(self.panel.decide(None, [self.missing]*3), self.missing)
        votes = [self.missing, self.named, self.missing]
        self.assertEqual(self.panel.decide(None, votes), self.named)
        self.panel.models[0].classify.return_value = Claim("report", self.p, 0)
        self.assertEqual(self.panel.decide(None, votes), self.missing)

    def test_never_borrows_from_an_assertion_or_another_predicate(self):
        for vote in (None, Claim("assert", self.p), Claim("report", Parse("empty", 7, 10), 4)):
            self.assertEqual(self.panel.decide(None, [vote, self.missing, self.missing]),
                             self.missing)
        for net in self.panel.models:
            net.classify.assert_not_called()

    def test_source_vote_can_only_withhold_an_adoption_or_attribution(self):
        from claim_source import Checked
        reader = Checked.__new__(Checked)
        reader.panel, reader.checks = Mock(), [Mock() for _ in range(3)]
        for i, check in enumerate(reader.checks):
            check.anonymous.return_value = i < 2
        for kind in ("assert", "assistant", "report", "ask", "deny", "other", "uncertain"):
            original = self.named if kind == "report" else Claim(kind, self.p)
            reader.panel.classify.return_value = original
            expected = (Claim("unattributed", self.p)
                        if kind in ("assert", "assistant", "report") else original)
            self.assertEqual(reader.classify(None), expected)
        reader.panel.classify.return_value = self.named
        reader.checks[0].anonymous.return_value = False
        self.assertEqual(reader.classify(None), self.named)


class ClaimBindingTests(unittest.TestCase):
    def test_case_follows_original_tokens_and_never_shifts_addresses(self):
        from concepts import capitals, tokenize
        line = "I hear Leo’s bin is Full."
        words = tokenize(line)
        self.assertEqual(words, ("i", "hear", "leo", "'", "s", "bin", "is", "full", "."))
        self.assertEqual([i for i, value in enumerate(capitals(line, words)) if value], [0, 2, 7])
        self.assertEqual(capitals(line.lower(), words), (False,) * len(words))
        self.assertEqual(capitals(line, words[:-1]), (False,) * (len(words)-1))

    def test_shadow_sources_leave_the_default_alone(self):
        from claims import register
        from reader_registry import Registry
        registry = Registry()
        register(registry, Path("."))
        for name in ("context", "units", "agreement", "source", "cased", "folded"):
            self.assertEqual(registry.bind("claims", 1, name=name).name, name)
        self.assertEqual(registry.bind("claims", 1).name, "paired")
        with self.assertRaises(ValueError):
            register(Registry(), Path("."), default="unknown")


RESULTS = Path(__file__).resolve().parents[1] / "experiments" / "results"
WEIGHTS = [RESULTS / folder / f"{arm}-{seed}.pt"
           for folder, arm in (("concept-readers", "replay"), ("grammar-relations", "ordered"),
                               ("object-readers", "bound"), ("object-readers", "veto"),
                               ("claim-pairs", "marked"))
           for seed in (11, 23, 47)]


@unittest.skipUnless(find_spec("torch") and all(p.is_file() for p in WEIGHTS),
                     "requires local chat and paired claim checkpoints")
class OfflineClaimChatTests(unittest.TestCase):
    def setUp(self):
        from dialogue import Chat
        for target in ("socket.socket.connect", "local_dialogue.request", "torch.Tensor.backward"):
            self.enterContext(patch(target, side_effect=AssertionError(target)))
        self.chat = Chat(concepts=True)
        self.assertEqual(self.chat.claim_binding.name, "paired")
        self.say = self.chat.reply
        self.say("A mivlet is a box that holds six beads.")
        self.assertEqual(self.chat.concepts.records["mivlet"].capacity, 6)
        self.relations = self.chat.concepts.relations

    def test_denial_and_negated_condition_have_different_effects(self):
        self.say("I never said a full mivlet is a tork.")
        denial = self.relations.claim
        self.assertEqual((denial.kind, denial.rule.op), ("deny", "full"))
        self.assertFalse(self.relations.rules)
        self.say("A mivlet is a tork when it isn't full.")
        rule = self.relations.rules["tork"]
        self.assertEqual((self.relations.claim.kind, rule.op), ("assert", "not_full"))
        self.say("My mivlets hold 0, 6 and 3 beads.")
        self.assertEqual(self.relations.last[0].matches, (1, 3))
        self.say("I deny that a mivlet is a tork when it isn't full.")
        self.assertEqual(self.relations.claim.kind, "deny")
        self.assertEqual(self.relations.rules["tork"], rule)
        self.assertEqual(self.relations.inventory["mivlet"].values, (0, 6, 3))
        self.say("reset")
        self.assertFalse(self.chat.concepts.records)
        self.assertFalse(self.chat.concepts.relations.rules)
        self.assertFalse(self.chat.concepts.relations.inventory)
        self.assertIsNone(self.chat.concepts.relations.claim)

    def test_dropping_an_unfamiliar_unit_cannot_create_a_numeric_rule(self):
        before = self.chat.concepts.records.copy()
        self.say("A mivlet is a tork if it has 3 keys.")
        self.assertEqual(self.chat.concepts.records, before)
        self.assertFalse(self.relations.rules)

    def test_report_speaker_switches_with_voice_and_does_not_teach(self):
        for text, name in (("Ida told Leo a full mivlet is a tork.", "ida"),
                           ("Ida was told by Leo a full mivlet is a tork.", "leo")):
            with self.subTest(text=text):
                answer = self.say(text)
                claim = self.relations.claim
                self.assertEqual((claim.kind, claim.who, claim.rule.op), ("report", name, "full"))
                self.assertIn(name, answer.casefold())
                self.assertFalse(self.relations.rules)

    def test_other_stances_are_recognized_without_a_write(self):
        before = self.chat.concepts.records.copy()
        for text, kind in (("Maybe a full mivlet is a tork.", "uncertain"),
                           ("You said that a full mivlet is a tork.", "assistant"),
                           ("Is it true that a full mivlet is a tork?", "ask")):
            with self.subTest(text=text):
                self.say(text)
                claim = self.relations.claim
                self.assertEqual((claim.kind, claim.rule.label, claim.rule.op), (kind, "tork", "full"))
                self.assertEqual(self.chat.concepts.records, before)
                self.assertFalse(self.relations.rules)
                self.assertFalse(self.relations.inventory)
