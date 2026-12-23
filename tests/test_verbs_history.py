"""Synthetic history checks with fixed readings and a two-word vocabulary."""
from collections import Counter
import unittest
from unittest.mock import Mock

from experiments.owner_replay import observer, verbs


class VerbsHistoryTest(unittest.TestCase):
    def setUp(self):
        self.sparse = Mock(frequency=Counter())
        self.prior = observer.Candidate(Mock(), self.sparse)
        self.reader = Mock()
        dictionary = Mock()
        dictionary.score.side_effect = lambda word, method: {"approved": 1, "rejected": -1}.get(word)
        self.chat = verbs.Candidate(self.prior, self.reader, dictionary)

    def tell(self, text, kind="now"):
        self.reader.return_value = verbs.Frame(kind, 1, 2, 0, 0)
        return self.chat.reply(text)

    def review(self, text, kind="now", mine=5, theirs=7):
        self.reader.return_value = verbs.Frame("review_" + kind, 1, 2, mine, theirs)
        return self.chat.reply(text)

    def ask(self, target="Nia bin", kind="now"):
        self.sparse.scores.return_value = ("ask_" + kind, None)
        return self.chat.reply(f"What is the {kind} figure for {target}?")

    def test_opposing_judgments_follow_the_user_in_either_order(self):
        source = "Nia bin holds 3 bolts"
        for first, second in (("I approved Jo rejected", "Jo rejected I approved"),
                              ("I rejected Jo approved", "Jo approved I rejected")):
            for clause, mine, theirs in ((first, 5, 7), (second, 7, 5)):
                with self.subTest(clause=clause):
                    self.chat.reset()
                    self.tell(source)
                    change = f"Nia bin 8 {clause}"
                    _, basis = self.review(change, mine=mine, theirs=theirs)
                    self.assertEqual(basis, f"“{source}” “{change}”")
                    if "I approved" in clause:
                        self.assertEqual(self.ask(), ("The current count is 8.", basis))
                    else:
                        self.assertEqual(self.ask(), ("The current count is 3.", f"“{source}”"))

    def test_owner_box_and_kind_must_all_match(self):
        original = "Nia bin holds 3 bolts"
        self.tell(original)
        self.tell("Nia crate holds 7 bolts")
        self.tell("Rae bin holds 5 bolts")
        source = "Nia bin fits at most 9 bolts"
        self.tell(source, "limit")
        update = "Nia bin 6 I approved Jo rejected"
        self.review(update)
        change = "Nia bin 12 I approved Jo rejected"
        self.review(change, "limit")
        self.assertEqual(self.ask(kind="limit"), ("The limit is 12.", f"“{source}” “{change}”"))
        self.assertEqual(self.ask(), ("The current count is 6.", f"“{original}” “{update}”"))
        for target, value in (("Nia crate", 7), ("Rae bin", 5)):
            self.assertEqual(self.ask(target)[0], f"The current count is {value}.")

    def test_citations_keep_only_accepted_revisions_in_order(self):
        source = "Nia bin holds 3 bolts"
        first = "Nia bin 8 I approved Jo rejected"
        refused = "Nia bin 4 I rejected Jo approved"
        second = "Nia bin 6 I approved Jo rejected"
        self.tell(source)
        self.review(first)
        self.assertEqual(self.review(refused)[1], f"“{source}” “{first}” “{refused}”")
        self.review(second)
        self.assertEqual(self.ask(), ("The current count is 6.", f"“{source}” “{first}” “{second}”"))
        self.assertEqual(self.chat.selected[0].evidence, ((1, source), (2, first), (4, second)))

    def test_missing_or_shared_verb_addresses_cannot_authorize_a_change(self):
        for mine, theirs in ((None, 7), (5, None), (0, 7), (5, 0), (5, 5), (5, 3)):
            with self.subTest(mine=mine, theirs=theirs):
                self.chat.reset()
                self.tell("Nia bin holds 3 bolts")
                reply = self.review("Nia bin 8 I approved Jo rejected", mine=mine, theirs=theirs)
                self.assertEqual(reply[0], "I can't tell which figure to use.")
                self.assertEqual(self.chat.selected, ())
                self.assertEqual(self.ask()[0], "The current count is 3.")

    def test_missing_target_does_not_create_an_observation(self):
        self.tell("Rae bin holds 3 bolts")
        self.tell("Nia crate holds 5 bolts")
        reply = self.review("Nia bin 8 I approved Jo rejected")
        self.assertEqual(reply[0], "I can't tell which figure to use.")
        self.assertIsNone(self.ask())

    def test_unknown_user_verb_does_not_borrow_the_other_judgment(self):
        self.tell("Nia bin holds 3 bolts")
        reply = self.review("Nia bin 8 I considered Jo approved")
        self.assertEqual(reply[0], "I can't tell which figure to use.")
        self.assertEqual(self.ask()[0], "The current count is 3.")

    def test_unconfirmed_target_stays_unconfirmed(self):
        source = "Nia bin might hold 3 bolts"
        self.chat.index = 1
        self.chat.advance(observer.Event(1, source, "now", "unconfirmed", 3, "nia", None, None,
                                         "bin", frozenset(), ((1, source),)))
        reply = self.review("Nia bin 8 I approved Jo rejected")
        self.assertEqual(reply[0], "I can't tell which figure to use.")
        self.assertEqual(self.ask(), ("I don't have a confirmed current count.", f"“{source}”"))

    def test_split_or_unrelated_numeric_reading_never_delegates_an_edit(self):
        self.prior.panel.return_value.act = "edit"
        self.sparse.scores.return_value = ("now", "edit")
        self.tell("Nia bin holds 3 bolts")
        for act in (None, "other"):
            with self.subTest(act=act):
                self.assertIsNone(self.tell("Make that 8 bolts", act))
                self.prior.panel.assert_not_called()
                self.assertIsNone(self.chat.lines[-1])
        self.assertEqual(self.ask()[0], "The current count is 3.")

    def test_direct_assertions_require_both_verb_positions_to_be_zero(self):
        for kind in ("now", "limit"):
            for mine, theirs in ((None, 0), (0, None), (5, 0), (0, 7), (5, 7)):
                with self.subTest(kind=kind, mine=mine, theirs=theirs):
                    self.chat.reset()
                    self.reader.return_value = verbs.Frame(kind, 1, 2, mine, theirs)
                    self.assertIsNone(self.chat.reply("Nia bin 8 I approved Jo rejected"))
                    self.assertIsNone(self.chat.heard)
                    self.assertIsNone(self.ask(kind=kind))

    def test_repeated_and_conflicting_sources_both_leave_the_target_ambiguous(self):
        first = "Nia bin holds 3 bolts"
        for second in (first, "Nia bin holds 5 bolts"):
            with self.subTest(second=second):
                self.chat.reset()
                self.tell(first)
                self.tell(second)
                reply = self.review("Nia bin 8 I approved Jo rejected")
                self.assertEqual(reply[0], "I can't tell which figure to use.")
                answer, basis = self.ask()
                if first == second:
                    self.assertEqual(answer, "The current count is 3.")
                    self.assertEqual(self.chat.selected[0].evidence, ((2, second),))
                else:
                    self.assertEqual(self.chat.last.action, "conflict")
                    self.assertEqual(basis, f"“{first}” “{second}”")

    def test_layered_delegation_requires_an_explicit_vote_against_both_roles(self):
        self.chat.method = "layered"
        self.sparse.scores.return_value = ("other", None)
        for act, a, b in (("other", None, 0), ("now", 0, None), ("limit", 5, 0),
                          (None, 0, 0), ("review_now", 0, 0)):
            self.reader.return_value = verbs.Frame(act, 1, 2, a, b)
            self.chat.reply("Nia bin 8 I approved Jo rejected")
            self.prior.panel.assert_not_called()
        self.prior.panel.return_value.act = "other"
        self.tell("Nia bin holds 3 bolts", "other")
        self.prior.panel.assert_called_once()

    def test_reset_clears_readings_history_and_citations(self):
        self.tell("Nia bin holds 3 bolts")
        self.review("Nia bin 8 I approved Jo rejected")
        self.assertIsNotNone(self.chat.judgment)
        self.assertTrue(self.chat.selected)
        self.chat.reset()
        self.assertIsNone(self.chat.frame)
        self.assertIsNone(self.chat.judgment)
        self.assertEqual(self.chat.selected, ())
        self.assertEqual(self.chat.lines, ())
        self.assertEqual(self.chat.index, 0)
        self.assertIsNone(self.ask())
