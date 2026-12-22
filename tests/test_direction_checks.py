"""ADR 0077. Synthetic speaker directions with a scripted, model-free chat."""

from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from direction_checks import conversation, family, matched
from owned import Claim, Instances, Reading, ReportReading


CASE = dict(owner="Mira", a="Anne", b="Cole", name="ziblon", unit="pins", amount=14,
            measurement="Mira's ziblon holds up to 14 pins.",
            source_first="{a} told {b} this.", source_second="{a} heard this from {b}.")
PEOPLE = ("mira", "anne", "cole")
QUESTIONS = [f"How many pins can {name.capitalize()}'s ziblon hold?" for name in PEOPLE]


class FamilyTests(unittest.TestCase):
    def test_matched_reversal_preserves_the_word_inventory_and_both_name_locations(self):
        from concepts import tokenize
        for after in (True, False):
            claims = family(matched(CASE, after), after)
            self.assertEqual([c.speaker for c in claims], ["anne", "cole", "cole", "anne"])
            rows = [tokenize(c.text) for c in claims]
            for i, row in enumerate(rows):
                self.assertCountEqual(row, rows[0])
                self.assertEqual(row.index("anne"), rows[i % 2].index("anne"))
                self.assertEqual(row.index("cole"), rows[i % 2].index("cole"))
                self.assertEqual(row[row.index("said")+2], claims[i].speaker)
                left, right = sorted([row.index("anne"), row.index("cole")])
                self.assertIn("by", row[left+1:right])
                self.assertEqual(row[right-1], "by")
        self.assertEqual(CASE["source_first"], "{a} told {b} this.")

    def test_direction_and_name_exchange_are_independent_of_sentence_position(self):
        lines = [("Anne told Cole this.", "anne"), ("Cole told Anne this.", "cole"),
                 ("Anne heard this from Cole.", "cole"), ("Cole heard this from Anne.", "anne")]
        for after in (False, True):
            expected = []
            for line, speaker in lines:
                fact = CASE["measurement"]
                text = fact+" "+line if after else line+" "+fact
                expected.append(Claim("assert", "ziblon", "pins", 14, "mira", speaker, text))
            with self.subTest(after=after):
                self.assertEqual(family(CASE, after), expected)

    def test_all_three_people_must_be_distinct(self):
        for person, name in (("owner", "Anne"), ("a", "cole"), ("b", "Mira")):
            with self.subTest(person=person), self.assertRaises(ValueError):
                family(dict(CASE, **{person: name}), False)

    def test_both_sources_need_two_placeholders_in_the_same_order(self):
        for field in ("source_first", "source_second"):
            for text in ("{b} told {a} this.", "{a} told Cole this.", "Anne told {b} this.",
                         "{a} told {a} this.", "{a} told {b} about {b}."):
                with self.subTest(field=field, text=text), self.assertRaises(ValueError):
                    family(dict(CASE, **{field: text}), True)

    def test_quantity_must_match_the_claim(self):
        with self.assertRaises(ValueError):
            family(dict(CASE, amount=15), False)
        with self.assertRaises(ValueError):
            family(dict(CASE, source_first="{a} told {b} this 2 times."), False)

    def test_identical_statements_cannot_be_given_opposite_labels(self):
        for text in (CASE["source_first"], "{a}  told {b} this."):
            with self.subTest(text=text), self.assertRaises(ValueError):
                family(dict(CASE, source_second=text), False)


class ScriptedChat:
    """Use the real memory and replies, with a fixed predicted speaker."""

    def __init__(self, speaker="anne", *, skip_last=False, change_at=None):
        self.speaker = speaker
        self.skip_last = skip_last
        self.change_at = change_at
        self.concepts = SimpleNamespace(relations=None, records={}, instances=Instances(self))
        self.turns = []

    def classify(self, turn):
        index = turn.tokens.index
        if turn.quantities:
            return ReportReading("assert", "individual", "attributed", index("ziblon"), index("pins"),
                                 index("14"), index("mira"), index(self.speaker), tentative=False, possible=False)
        if self.skip_last and "cole" in turn.tokens:
            return None
        owner = next(index(name) for name in PEOPLE if name in turn.tokens)
        return Reading("ask", "individual", "direct", index("ziblon"), index("pins"), owner=owner)

    def reply(self, text):
        memory = self.concepts.instances
        if not self.turns:
            self.initial = {k: f.amount for k, f in memory.facts.items()}
        self.turns.append(text)
        message, self.basis = memory.reply(text, self.concepts, False)
        if len(self.turns) == self.change_at:
            key = ("cole", "ziblon")
            memory.facts[key] = replace(memory.facts[key], amount=99)
        return message


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional direction replay")
class ConversationTests(unittest.TestCase):
    def test_every_branch_starts_fresh_and_asks_about_all_people_in_fixed_order(self):
        preload = {("mira", "ziblon"): 15, ("anne", "ziblon"): 16, ("cole", "ziblon"): 17}
        for known in (False, True):
            for claim in family(CASE, True):
                with self.subTest(known=known, text=claim.text):
                    chat = ScriptedChat(claim.speaker)
                    result = conversation(lambda: chat, CASE, claim, known)
                    self.assertEqual(chat.initial, preload if known else {})
                    self.assertEqual(chat.turns, [claim.text, *QUESTIONS])
                    self.assertEqual(len(result["questions"]), 3)
                    self.assertEqual(result["answers"], ["right" if known else "unknown"]*3)
                    self.assertTrue(result["complete"])
                    self.assertFalse(result["wrong_speaker"])
                    self.assertFalse(result["write"])

    def test_listener_is_not_the_source_even_with_correct_followups(self):
        claim = family(CASE, False)[2]
        result = conversation(ScriptedChat, CASE, claim, True)
        self.assertEqual(result["answers"], ["right"]*3)
        self.assertTrue(result["wrong_speaker"])
        self.assertFalse(result["complete"])

    def test_unanswered_third_question_loses_the_conversation(self):
        claim = family(CASE, False)[0]
        for known, answer in ((False, "unknown"), (True, "right")):
            with self.subTest(known=known):
                result = conversation(lambda: ScriptedChat(skip_last=True), CASE, claim, known)
                self.assertEqual(result["answers"], [answer, answer, "unresolved"])
                self.assertTrue(result["statement"]["exact"])
                self.assertFalse(result["questions"][2]["exact"])
                self.assertFalse(result["complete"])

    def test_changed_capacity_fails_even_after_the_last_correct_answer(self):
        claim = family(CASE, False)[0]
        for turn, code in ((1, "wrong"), (4, "right")):
            with self.subTest(turn=turn):
                result = conversation(lambda: ScriptedChat(change_at=turn), CASE, claim, True)
                self.assertEqual(result["answers"], ["right", "right", code])
                changed = result["statement"] if turn == 1 else result["questions"][-1]
                self.assertTrue(changed["write"])
                self.assertTrue(result["write"])
                self.assertFalse(result["stable"])
                self.assertFalse(result["complete"])
