"""Synthetic votes, token addresses and generated syntax. No fits or replay inputs."""
from importlib.util import find_spec
from pathlib import Path
from random import Random
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"
with patch.object(sys, "path", [str(ROOT), *sys.path]):
    import event_opened
    from event_roles import Frame, Position, assess, tokens


class EventRoleTests(unittest.TestCase):
    def test_position_preserves_case_and_punctuation(self):
        words = tokens("At noon, Pia saw Ren sort 4 mugs.")
        self.assertEqual(Position()(words, False), Frame(3))
        self.assertEqual(Position(True)(words, False), Frame(5))
        self.assertEqual(Position()(words, True), Frame(ambiguous=True))
        self.assertEqual(Position()(tokens("Pia sorted 4 mugs."), False), Frame(0))
        self.assertEqual(Position()(tokens("How many?"), True), Frame())
        self.assertEqual(len(tokens("."*95)), 95)
        for raw in ("."*96, "x"*601, "Pié"):
            self.assertEqual(tokens(raw), ())

    def test_identity_and_action_are_independent_checks_on_original_words(self):
        source = tokens("Pia said Ren sold 4 mugs.")
        lemmas = {"sold": {"sell"}, "sell": {"sell"}}

        def check(person, verb, first=Frame(2, 3), second=Frame(0, 1), **options):
            return assess(source, (person, verb), first, second, lemmas, **options)

        self.assertEqual(check("REN", "Sold"), "literal")
        self.assertEqual(check("Ren", "sell"), "lemma")
        self.assertEqual(check("Pia", "sell"), "other person")
        self.assertEqual(check("Pia", "sell", identity=False), "lemma")
        self.assertEqual(check("Pia", "buy", identity=False), "other action")
        self.assertEqual(check("Pia", "buy", action=False), "other person")
        self.assertEqual(check("Ren", "buy", action=False), "unchecked")
        self.assertEqual(check("Ren", "sell", first=Frame(verb=3)), "unresolved")
        self.assertEqual(check("we", "sell", second=Frame(verb=1)), "lemma")
        self.assertEqual(check("Ren", "sell", second=Frame(0)), "unchecked")
        self.assertEqual(check("Ren", "sell", first=Frame(ambiguous=True),
                               identity=False, action=False), "ambiguous")

    def test_crossed_positions_and_missing_action_credit(self):
        # The first-word fallback invents a name for "At" in only one history.
        unnamed = [(tokens(scene), tokens("How many?"), None, None)
                   for scene in ("At noon we sold 4 mugs.", "4 mugs sold.")]
        with patch.object(event_opened, "opened", return_value=unnamed):
            for last in (False, True):
                report = event_opened.report(Position(last), {})
                self.assertEqual(report["opened"], dict(sessions=2, unnamed=2, invented_person=1))
                row = report["crossed"]
                self.assertEqual((row["correct_people"], row["query"]), (128, 256))
                self.assertEqual((row["verbs"], row["joint"]), (0, 0))
                self.assertEqual((row["same"], row["different"]), (64, 192))
                self.assertEqual((row["admit"], row["false_admit"]), (32, 96))
                self.assertEqual(row["accepted_without_action_link"], 128)
                self.assertEqual(report["with_pronoun"]["correct_people"], 128 if last else 64)

    def test_matching_spelling_does_not_earn_credit_for_the_wrong_address(self):
        source = tokens("REN saw Ren sort 4 mugs.")
        rows = [(source, tokens("Did Ren sort?"), "Ren", "Ren", "sort", "sort"),
                (source, tokens("Did Ren buy?"), "Ren", "Ren", "sort", "buy")]
        with (patch.object(event_opened, "opened", return_value=[]),
              patch.object(event_opened, "crossed", return_value=rows)):
            for actor, exact in ((0, 0), (2, 2)):
                def read(words, query, actor=actor):
                    return Frame(1, 2) if query else Frame(actor, 3)

                row = event_opened.report(read, {})["crossed"]
                self.assertEqual((row["verbs"], row["joint"]), (2, exact))
                self.assertEqual((row["admit"], row["false_admit"]), (1, 0))
                unchecked = event_opened.report(read, {}, action=False)["crossed"]
                self.assertEqual(unchecked["false_admit"], 1)
                self.assertEqual(unchecked["accepted_without_action_link"], 2)


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class EventReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import event_reader
        cls.reader = event_reader
        cls.fit = event_reader.fit

    def test_one_actor_and_one_predicate_allow_a_bystander_or_no_name(self):
        frame = self.reader.frame
        self.assertEqual(frame([3, 0, 1, 2]), Frame(2, 3))
        self.assertEqual(frame([0, 2, 0]), Frame(verb=1))
        self.assertEqual(frame([0, 0]), Frame())
        for tags in (None, [1, 0, 1, 2], [1, 2, 2]):
            self.assertTrue(frame(tags).ambiguous)

    def test_presence_gates_and_mode_tag_never_decide_token_roles(self):
        # All gates decline and the three votes disagree on the mode prefix.
        vote = Mock(return_value=[(False, [0, 3, 0, 1, 2]), (False, [1, 0, 0, 1, 2]),
                                  (False, [2, 3, 0, 0, 2])])
        read = self.reader.Tagger("joint", {"saw": 3}, vote)
        self.assertEqual(read(tokens("Pia saw Ren sort"), False), Frame(2, 3))
        vote.assert_called_once_with(("<source>", "<title>", "saw", "<title>", "<other>"))
        vote.return_value = [(True, [0, i]) for i in (0, 1, 2)]
        self.assertEqual(read(("Ren",), True), Frame(ambiguous=True))
        vote.assert_called_with(("<query>", "<title>"))
        vote.reset_mock()
        for words in ((), ("Ren",)*self.fit.reader.WIDTH):
            self.assertIsNone(read.tags(words, "source"))
        vote.assert_not_called()

    def test_vocabulary_and_mode_encoding_with_and_without_case(self):
        words = ("Ren", "SORT", "4", "two", "mugs")
        vocab = {"sort": 3, "mugs": 4}
        self.assertEqual(self.fit.prepare(words, "pos", vocab),
                         ("<pos>", "<title>", "<other>", "4", "two", "mugs"))
        vote = Mock(return_value=[(True, [0]*6)]*3)
        self.assertEqual(self.reader.Tagger("lower", vocab, vote)(words, True), Frame())
        vote.assert_called_once_with(("<query>", "<other>", "sort", "4", "two", "mugs"))

    def test_generated_labels_follow_the_actor_and_predicate_across_turns(self):
        rng = Random(1)
        rng.choice = lambda bank: bank[0]
        with (patch.object(self.fit, "Random", return_value=rng),
              patch.object(self.fit, "ACTIVE", ("With % watching, @ ! #.",)),
              patch.object(self.fit, "QUESTIONS", ("How many $ did @ ! near %?",))):
            rows = self.fit.generated()
            source, labels, mode = next(rows)
            query, tags, request = next(rows)
        self.assertEqual((mode, request), ("source", "query"))
        self.assertEqual(labels, (0, 3, 0, 0, 1, 2) + (0,)*(len(source)-6))
        self.assertEqual(tags, (0, 0, 0, 0, 1, 2, 0, 3, 0))
        self.assertEqual((source[4], source[1], source[5]), (query[4], query[7], query[5]+"ed"))

    def test_presence_labels_and_auxiliary_rows_use_only_training_examples(self):
        generated = [(("Ren", "sort"), (1, 2), "source"), (("sort",), (2,), "query")]
        grammar = [(("Pia", "sort"), (1, 2)), (("we", "sort"), (0, 2))]
        with (patch.object(self.fit, "generated", return_value=generated),
              patch.object(self.fit.mention_ewt, "examples", return_value=grammar) as ewt):
            syntax = self.fit.examples("syntax")
            ewt.assert_not_called()
            joint = self.fit.examples("joint")
            ewt.assert_called_once_with("train")
        self.assertEqual(syntax[0], (("<source>", "<title>", "<other>"), 1, [0, 1, 2]))
        self.assertEqual(joint, [(("<source>", "<title>", "sort"), 1, [0, 1, 2]),
                                 (("<query>", "sort"), 0, [0, 2]),
                                 (("<pos>", "<title>", "sort"), 1, [0, 1, 2]),
                                 (("<pos>", "<other>", "sort"), 0, [0, 0, 2])])
