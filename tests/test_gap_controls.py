"""Synthetic position controls and paired owner readings for ADR 0055."""

from dataclasses import replace
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from gap_controls import Position, Probe
from owned import Reading, ReportReading, request
from report_vocabulary import Gap


class PositionTests(unittest.TestCase):
    def test_first_last_and_unique_count_only_eligible_words(self):
        turn = request("Miles brams that Lars owns 5 pins.")
        verb, unit = Gap(turn.tokens.index("brams")), Gap(turn.tokens.index("pins"))
        for vocab, expected in (({"owns"}, [verb, unit, None]),
                                ({"owns", "pins"}, [verb]*3),
                                ({"owns", "pins", "brams"}, [None]*3)):
            with self.subTest(vocab=vocab):
                self.assertEqual([Position(vocab, m).classify(turn)
                                  for m in ("first", "last", "unique")], expected)

    def test_repeated_word_has_no_unique_address(self):
        turn = request("Miles brams and brams again.")
        for method in ("first", "last", "unique"):
            self.assertIsNone(Position(set(), method).classify(turn))
        with self.assertRaises(ValueError):
            Position(set(), "middle")


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.text = "Ada brams Bo's box can hold 5 pins today."
        self.turn = request(self.text)
        self.vocab = {"ada", "bo", "s", "box", "can", "hold", "pins", "today"}
        index = self.turn.tokens.index
        self.verb = Gap(index("brams"))
        self.says = ReportReading("assert", "individual", "attributed",
                                  name=index("box"), unit=index("pins"), number=index("5"),
                                  owner=index("bo"), speaker=index("ada"),
                                  tentative=False, possible=False)
        self.thinks = replace(self.says, act="uncertain", tentative=True)
        self.owner = Mock()

    def test_only_substitute_one_word_and_preserve_possibility(self):
        for possible in (False, True):
            with self.subTest(possible=possible):
                self.owner.reset_mock()
                self.owner.classify.side_effect = [
                    replace(self.says, possible=possible, act="uncertain" if possible else "assert"),
                    replace(self.thinks, possible=possible)]
                self.assertEqual(Probe(self.vocab, self.owner).classify(self.turn), self.verb)
                self.assertEqual(self.owner.classify.call_args_list,
                                 [call(request(self.text.replace("brams", word)))
                                  for word in ("says", "thinks")])

    def test_both_directions_require_well_formed_matching_reports(self):
        a, b = self.says, self.thinks
        plain = Reading(a.act, a.scope, a.source, a.name, a.unit, a.number, a.owner, a.speaker)
        for pair in ((None, b), (a, None), (plain, b), (b, b), (a, a),
                     (a, replace(b, possible=True)), (replace(a, act="uncertain"), b),
                     (a, replace(b, act="assert")), (a, replace(b, speaker=b.owner, owner=b.speaker)),
                     (replace(a, number=-1), replace(b, number=-1))):
            with self.subTest(pair=pair):
                self.owner.classify.side_effect = pair
                self.assertIsNone(Probe(self.vocab, self.owner).classify(self.turn))

    def test_even_agreeing_roles_cannot_use_the_proposed_verb(self):
        for role in ("speaker", "owner", "name", "unit"):
            with self.subTest(role=role):
                self.owner.classify.side_effect = [
                    replace(p, **{role: self.verb.index}) for p in (self.says, self.thinks)]
                self.assertIsNone(Probe(self.vocab, self.owner).classify(self.turn))

    def test_search_requires_a_unique_verified_position_even_without_an_s_suffix(self):
        probe = Probe(self.vocab - {"today"}, self.owner)
        self.owner.classify.side_effect = [None, self.says, self.thinks]
        self.assertEqual(probe.classify(self.turn), Gap(self.turn.tokens.index("today")))
        self.owner.classify.side_effect = [self.says, self.thinks]*2
        self.assertIsNone(probe.classify(self.turn))

    def test_checked_pointer_never_searches_other_candidates(self):
        pointer = Mock()
        probe = Probe(self.vocab - {"today"}, self.owner, pointer)
        for guess in (None, 1, Gap(True), Gap(-1), Gap(self.says.number), Gap(self.says.name)):
            with self.subTest(guess=guess):
                pointer.classify.return_value = guess
                self.assertIsNone(probe.classify(self.turn))
        self.owner.classify.assert_not_called()
        selected = Gap(self.turn.tokens.index("today"))
        pointer.classify.return_value = selected
        self.owner.classify.side_effect = [self.says, None]
        self.assertIsNone(probe.classify(self.turn))
        self.owner.classify.side_effect = [self.says, self.thinks]
        self.assertEqual(probe.classify(self.turn), selected)
        expected = [call(request(self.text.replace("today", word))) for word in ("says", "thinks")]
        self.assertEqual(self.owner.classify.call_args_list, expected*2)
