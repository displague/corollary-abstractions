"""Request selection across both arithmetic paths, without trained checkpoints."""
from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, call, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class AskingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(patch.object(sys, "path", [str(ROOT), *sys.path]))
        import asking_reader
        cls.reader = asking_reader
        cls.fit = asking_reader.fit

    def trial(self, decision, protect=True):
        chat = self.reader.chat
        original = SimpleNamespace(name="overlap", base=SimpleNamespace())
        binding = chat.binding.Policy("full", original, None)
        with patch("chat_profiles.selected", return_value="reuse"):
            instance = chat.factory(chat.Policy(binding, decision, protect))
        instance.expression = None
        return instance

    def test_declined_fact_survives_and_question_is_checked_once_for_both_paths(self):
        fact = "Kira stored 8 plins and 3 glippets."
        query = "How many were stored in total?"
        decide = Mock(side_effect=[False, True])
        session = self.trial(decide)

        def propose(text):
            self.assertEqual(text, query)
            self.assertEqual(session.candidate.history, (fact,))
            self.assertEqual(session.candidate.previous, fact)
            return "11", "From the stored quantities"

        with (patch.object(session.problems.original, "reply", return_value=None) as ordinary,
              patch.object(session.candidate, "reply", side_effect=propose) as fallback):
            session.reply(fact)
            ordinary.assert_not_called()
            fallback.assert_not_called()
            self.assertIsNone(session.problems.problem)
            self.assertIsNone(session.candidate.trace)
            self.assertEqual(session.candidate.unanswered, fact)
            self.assertEqual(session.reply(query), "11")
            ordinary.assert_called_once()
            fallback.assert_called_once_with(query)
        self.assertEqual(session.basis, "From the stored quantities")
        self.assertEqual(decide.call_args_list, [call(fact, False), call(query, True)])
        self.assertEqual(session.paths, [dict(ask=False, fallback=True), dict(ask=True, fallback=True)])

    def test_reset_clears_observations_and_events_but_keeps_frozen_models(self):
        session = self.trial(Mock(return_value=False))
        for i in range(5):
            session.reply(f"Kira stored {i+1} plins and 7 glippets.")
        self.assertEqual(len(session.paths), 5)
        self.assertEqual(len(session.recent), 4)
        self.assertTrue(session.candidate.unanswered)
        prior = session.problems.original
        prior.problem, prior.status = object(), "loaded"
        prior.native, prior.models = object(), [object()]
        session.reply("reset")
        self.assertFalse(session.paths or session.path or session.recent)
        self.assertFalse(session.candidate.history or session.candidate.unanswered or session.candidate.previous)
        self.assertIsNone(session.problems.problem)
        self.assertIsNot(session.problems.original, prior)
        self.assertIs(session.problems.native, prior.native)
        self.assertIs(session.problems.models, prior.models)

    def test_pending_edit_gets_first_refusal_and_may_replace_the_active_problem(self):
        decide = Mock(return_value=False)
        session = self.trial(decide)
        prior = session.problems.original
        prior.problem = object()
        replacement = object()

        def edit(text, **kwargs):
            prior.problem = replacement
            return "9", "Corrected total"

        with patch.object(prior, "reply", side_effect=edit):
            self.assertEqual(session.reply("Actually, make that nine."), "9")
        self.assertEqual(session.path, dict(active=True, word="changed"))
        self.assertIs(session.problems.problem, replacement)
        decide.assert_not_called()
        with patch.object(prior, "reply", return_value=None):
            session.reply("Those are the final counts.")
        self.assertEqual(session.path, dict(active=True, ask=False, fallback=True))
        decide.assert_called_once_with("Those are the final counts.", True)

    def test_fallback_only_control_does_not_block_ordinary_word_problem(self):
        decide = Mock(return_value=False)
        session = self.trial(decide, protect=False)
        with patch.object(session.problems.original, "reply", return_value=("42", "ordinary")):
            self.assertEqual(session.reply("How many glippets were stored?"), "42")
        decide.assert_not_called()
        self.assertFalse(session.path.get("fallback"))

    def test_vocabulary_hides_magnitudes_and_unfamiliar_forms_before_bag_sort(self):
        vocab = {"count": 3, "now": 4}
        words = self.fit.words("Count Zibbs, nine, 3333333333, ² now?!")
        self.assertEqual(words, ("count", "zibbs", "0", "0", "0", "now"))
        self.assertEqual(words, self.fit.words("count zibbs 7 8 9 now"))
        view = self.fit.encode(words, vocab, "ordered")
        self.assertEqual(view, ("count", "<other>", "0", "0", "0", "now"))
        self.assertEqual(self.fit.encode(words, vocab, "generated"), view)
        self.assertEqual(self.fit.encode(words, vocab, "bag"), tuple(sorted(view)))
        with self.assertRaises(ValueError):
            self.fit.encode(words, vocab, "other")

    def test_only_order_separates_matched_requests_and_labels_do_not_change(self):
        rows = [(("you", "count"), 1), (("count", "you"), 0), (("count", "you"), 0)]
        vocab = {"count": 3, "you": 4}
        _, ordered = self.fit.dataset(rows, vocab, "ordered")
        _, bag = self.fit.dataset(rows, vocab, "bag")
        self.assertEqual(ordered["labels"], bag["labels"])
        self.assertEqual((ordered["forced"], bag["forced"]), (0, 1))

    def test_majority_single_voter_and_malformed_vote(self):
        ballot = Mock(return_value=[False, True, True])
        reader = self.reader.Decision("ordered", {}, ballot)
        self.assertTrue(reader("Seven tiles.", False))
        self.assertTrue(reader("Seven tiles.", True))
        self.assertEqual(ballot.call_args_list, [call(("0", "<other>"))]*2)
        self.assertFalse(self.reader.Decision("ordered", {}, ballot, single=0)("Seven tiles.", True))
        for value in ([True, False], [True, 1, True]):
            ballot.return_value = value
            with self.assertRaises(ValueError):
                reader("Seven tiles.", True)

    def test_out_of_scope_keeps_previous_behavior_and_does_not_vote(self):
        ballot = Mock(return_value=[False, True, False])
        reader = self.reader.Decision("bag", {}, ballot)
        self.assertTrue(reader("?!", False))
        self.assertTrue(reader("tiles "*(self.fit.reader.WIDTH+1), True))
        ballot.assert_not_called()
        self.assertFalse(reader("tiles "*self.fit.reader.WIDTH, False))
        self.assertEqual((reader.calls, reader.skipped), (1, 2))
