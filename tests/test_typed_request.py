"""Synthetic requests, votes and noun paths. No fitted readers or replay inputs."""
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"
SCENE = "Pia saw Ren sort 4 blue mugs and 7 jars."
QUESTION = "Count clean cups for Ren."
TEXT = SCENE+" "+QUESTION
ROLES = [0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 3, 3, 0, 2, 0]
GROUPS = [0, 0, 0, 0, 1, 2, 2, 0, 1, 2, 0, 3, 0, 0, 0, 0, 0]


class Index:
    def known(self, term):
        return term in ("mugs", "jars", "cups")

    def path(self, term, category):
        return ("mugs", "cups") if (term, category) == ("mugs", "cups") else ()

    def lemma(self, key):
        return key


def panel(tags):
    def vote(words):
        return [(len(words) == len(tags), tags[:len(words)])]*3
    return vote


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class TypedRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import chat_profiles
            import typed_request
            from dialogue import Answer
            # Only the identity audit is needed. Keep the replay populations out.
            with patch.dict(sys.modules, typed_replay=Mock(), typed_fit=Mock()):
                import typed_audit
        cls.t = typed_request
        cls.profiles = chat_profiles
        cls.audit = typed_audit
        cls.answer = Answer

    def setUp(self):
        old = self.t.source.Policy("symbolic", (), Index())
        # The older panel declines and marks "count" as the category.
        # Only its quantity and item spans belong in the proposed count.
        nouns = Mock(return_value=[(False, GROUPS)]*3)
        self.policy = self.t.Strategy("words", panel(ROLES), nouns, Mock(), old)

    def test_owner_is_the_predicted_person_even_with_an_observer(self):
        attempt = self.t.Attempt(self.policy)
        value, basis = attempt.reply(TEXT)
        self.assertEqual(value, "4")
        trace = attempt.trace
        self.assertEqual(trace["roles"], dict(people=[2, 15], target=[12, 13]))
        self.assertEqual(trace["people"], ["ren", "ren"])
        self.assertEqual((trace["target"], trace["query"]), ("clean cups", "cups"))
        self.assertEqual(trace["parts"], [(4, "blue mugs", "mugs", ("mugs", "cups")),
                                          (7, "jars", "jars", ())])
        self.assertIn(TEXT, basis)
        self.assertIn("blue mugs", basis)
        changed = TEXT.replace("for Ren", "for Pia")
        self.assertIsNone(self.t.Attempt(self.policy).reply(changed))
        with patch.object(self.t.source, "resolve") as search:
            self.assertIsNone(self.t.Attempt(replace(self.policy, arm="scope")).reply(changed))
            search.assert_not_called()
        control = self.t.Attempt(replace(self.policy, arm="unbound"))
        self.assertEqual(control.reply(changed)[0], "4")
        self.assertEqual(control.trace["people"], ["ren", "pia"])
        self.assertIsNone(self.t.Attempt(self.policy).reply(TEXT.replace("cups", "pens")))
        self.policy.arithmetic.assert_not_called()

    def test_identity_audit_requires_the_right_address_even_for_equal_names(self):
        words = self.t.reader.tokens(TEXT.replace("Pia", "Ren"))
        other = (*words[:15], "pia", *words[16:])
        rows = [(words[:11], 0, ROLES[:11]), (words, 1, ROLES), (other, 1, ROLES)]
        observer = [1, 0, 0, *ROLES[3:]]
        for tags, expected in ((ROLES, 1), (observer, 0)):
            result = self.audit.identities(rows, panel(tags), {})
            self.assertEqual(result["admit_matching"], 1)
            self.assertEqual(result["admit_mismatch"], 0)
            self.assertEqual(result["unbound_mismatch"], 1)
            self.assertEqual(result["both_with_addresses"], expected)
        with self.assertRaisesRegex(ValueError, "identity leaked"):
            self.audit.identities(rows, panel(ROLES), {"ren": 3})

    def test_split_roles_require_unambiguous_addresses_on_the_correct_turn(self):
        words = self.t.reader.tokens(TEXT)
        for edits in ({0: 1}, {2: 2, 15: 1}, {2: 0, 4: 1}, {12: 0, 13: 0, 5: 3},
                      {12: 0, 11: 3}, {12: 0, 13: 0, 16: 3}):
            tags = ROLES.copy()
            for i, role in edits.items():
                tags[i] = role
            self.assertIsNone(self.t.roles(words, panel(tags), 11, check=False), edits)
        self.assertIsNone(self.t.roles(words, panel([0, 0, 0, *ROLES[3:]]), 11))
        self.assertIsNone(self.t.majority([(True, ROLES)]*2))
        self.assertIsNone(self.t.majority([(True, ROLES), (False, ROLES), (False, ROLES)]))
        self.assertIsNone(self.t.majority([(True, [i]) for i in (0, 1, 2)]))
        self.assertEqual(self.t.majority([(True, [0, 1]), (False, [2, 1]), (True, [2, 0])]), [2, 1])

    def test_join_counts_punctuation_but_new_quantities_exclude_history(self):
        for question in (QUESTION, "Is a mug an item?"):
            self.assertEqual(self.t.joined(SCENE, question), (SCENE+" "+question, 11))
        for amount in ("0", "123456789", "three", "a dozen"):
            raw = f"Now {amount} mugs?"
            self.assertEqual(self.t.joined(SCENE, raw), (raw, 0))

    def test_chat_uses_one_unanswered_turn_once_and_reset_discards_it(self):
        def route(raw, key):
            return chat._proposal(raw) or self.answer("No answer")

        for arm in ("words", "single"):
            with patch.object(self.profiles, "selected", return_value="standard"), patch("dialogue.Conversation"):
                chat = self.t.factory(replace(self.policy, arm=arm))
            with patch.object(chat, "_route", side_effect=route):
                self.assertEqual(chat.reply(SCENE), "No answer")
                self.assertEqual(chat.reply(QUESTION), "4" if arm == "words" else "No answer")
                if arm == "words":
                    self.assertTrue(chat.candidate.trace["prior"])
                    self.assertEqual(chat.candidate.trace["source"], SCENE)
                self.assertEqual(chat.reply(QUESTION), "No answer")
                chat.reply(SCENE)
                chat.reply("reset")
                self.assertEqual(chat.reply(QUESTION), "No answer")
                self.assertIsNone(chat.candidate.trace)

    def test_binary_program_route_and_quorum_controls(self):
        t = self.t
        a = t.paired_arithmetic
        raw = "We counted 4 and 7. How many in all?"
        decisions = panel([0]*len(t.reader.tokens(raw)))
        # A unique but weak addition vote from each synthetic reader.
        scores = a.torch.full((1, a.roles.MISSING+1), -1000.)
        scores[0, [1, 2*a.roles.SLOTS**2+1, a.roles.MISSING]] = a.torch.tensor([.4, .3, .3]).log()
        model = Mock(vocab={}, arm="linked", return_value=scores)
        records = {f"linked-{seed}": (Mock(), {}) for seed in a.roles.SEEDS}
        with (patch.object(t.expression_engine, "backend", return_value="rust"),
              patch.object(t.inventory_panel, "qualify", return_value=decisions),
              patch.object(a.sources, "records", return_value=records),
              patch.object(a.roles, "load", return_value=model)):
            for arm in ("words", "open", "scope", "open_quorum", "scope_quorum", "counts"):
                attempt = t.Attempt(t.build(arm, (), self.policy.old))
                answer = attempt.reply(raw)
                if arm in ("words", "open", "scope"):
                    self.assertEqual(answer[0], "11", arm)
                    self.assertEqual(attempt.trace["op"], "add")
                    self.assertEqual(attempt.trace["slots"], (0, 1))
                else:
                    self.assertIsNone(answer, arm)
                    self.assertIsNone(attempt.trace)

    def test_quorum_is_half_the_valid_probability_mass_not_two_hard_votes(self):
        a = self.t.paired_arithmetic
        scores = a.torch.full((3, a.roles.MISSING+1), -1000.)
        scores[:, 0] = 1000.  # An invalid repeated address must not dilute the vote.
        choices = [1, 2*a.roles.SLOTS**2+1, a.roles.MISSING]
        scores[:, choices] = a.torch.tensor([[.45, .30, .25], [.45, .30, .25], [.30, .35, .35]]).log()
        expected = (11, a.Program(a.Op.ADD, 0, 1))
        self.assertEqual(a._vote(scores, (4, 7), signed=False), expected)
        self.assertEqual(a._vote(scores, (4, 7), signed=False, quorum=True), (None, None))
        scores[:, choices] = a.torch.tensor([.50, .25, .25]).log()
        self.assertEqual(a._vote(scores, (4, 7), signed=False, quorum=True), expected)
        scores[:, choices] = a.torch.tensor([.25, .25, .50]).log()
        self.assertEqual(a._vote(scores, (4, 7), signed=False, quorum=True), ("missing", None))
