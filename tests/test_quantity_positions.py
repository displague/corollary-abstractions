"""Synthetic quartet controls for noun order, cue order and quantity placement."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from dialogue import Chat
from owned import NoteReading, Reading, request
from reader_registry import Registry


def case():
    lines = [f"For Maya's bobbin the {x} is {a} and the {y} is {b}. The known value is 4 beads."
             for a, b in (("known", "pending"), ("pending", "known"))
             for x, y in (("capacity", "count"), ("count", "capacity"))]
    return dict(people=["Maya"], name="bobbin", unit="beads", amount=4, turns=lines)


@unittest.skipUnless(find_spec("torch"), "optional quantity positions evaluation")
class QuantityPositionTests(unittest.TestCase):
    def setUp(self):
        import quantity_positions
        self.q = quantity_positions
        self.turns = [request(text) for text in case()["turns"]]

    def test_quartet_sets_both_orders_and_one_owner_question(self):
        facts, question = self.q.quartet(case())
        self.assertEqual([f.act for f in facts], ["assert", "contents", "contents", "assert"])
        for f in facts:
            self.assertEqual((f.owner, f.name, f.unit, f.amount), ("maya", "bobbin", "beads", 4))
        self.assertEqual((question.act, question.owner, question.amount), ("ask", "maya", None))
        self.assertEqual(question.text, "How many beads can Maya's bobbin hold?")

    def test_malformed_swaps_and_changed_positions_are_rejected(self):
        a, b, c, d = case()["turns"]
        for lines in ([a, b, c], [a, b, c, d, a], [b, a, c, d], [a, b, a, b], [a, d, c, b],
                      [a.replace("capacity", "limit"), b, c, d], [a, b, c, d+" count"],
                      [a, b, c, d.replace("4", "3")], [a, b, c, d.replace("Maya", "Mira")],
                      [a, b, c.replace("known", "set"), d.replace("known", "set")],
                      [a, b, c.replace("4 beads", "beads 4"), d.replace("4 beads", "beads 4")],
                      [a, b, c.replace("capacity is", "is capacity").replace("count is", "is count"),
                       d.replace("capacity is", "is capacity").replace("count is", "is count")]):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                self.q.quartet(dict(case(), turns=lines))

    def test_one_digit_can_coexist_with_incidental_numerals_without_rewriting_inputs(self):
        lines = ["One value. "+s for s in case()["turns"]]
        facts, _ = self.q.quartet(dict(case(), turns=lines))
        self.assertEqual([f.text for f in facts], lines)
        t = request(facts[0].text)
        self.assertEqual(len(t.quantities), 2)
        self.assertEqual(self.q.position(t), "contents")
        for new in (["3 values. "+s for s in lines],
                    [s.replace("4 beads", "beads 4") for s in lines],
                    lines[:2]+[s.replace("One value", "Value one") for s in lines[2:]]):
            with self.assertRaises(ValueError):
                self.q.quartet(dict(case(), turns=new))

    def test_position_shortcut_uses_last_preceding_noun_else_last_noun(self):
        self.assertEqual(self.q.position(request("The load, not the limit, is 4 beads in the count.")), "capacity")
        self.assertEqual(self.q.position(request("4 beads is the limit, not the load.")), "contents")
        self.assertIsNone(self.q.position(request("There are 4 beads.")))
        pairs = [{"pair": ["The limit is 4 beads.", "The load is 4 beads."]},
                 {"pair": ["4 beads is the count.", "4 beads is the capacity."]}]
        self.assertEqual(self.q.previous({"aa": pairs}), {"aa1": dict(before=True, right=True),
                                                          "aa2": dict(before=False, right=False)})
        labels = [self.q.position(t) for t in self.turns]
        self.assertEqual(labels, ["contents", "capacity", "contents", "capacity"])
        stats = self.q.prediction_counts({"aa1": labels})
        self.assertEqual((stats["exact"], stats["false_capacity"]), (2, 1))
        self.assertEqual((stats["noun_pairs"], stats["cue_pairs"], stats["quartets"]), (1, 0, 0))

    def test_projected_positions_and_missing_cue_words_have_the_same_collisions(self):
        positions = [(t.tokens.index("capacity"), t.tokens.index("count"), t.quantities) for t in self.turns]
        vocab = {"capacity": 3, "count": 4}
        masked = [self.q.encode(t.tokens, vocab, "matched") for t in self.turns]
        for codes in (positions, masked):
            self.assertEqual(self.q.ceiling({"aa1": codes}),
                             dict(distinct=2, conflicts=2, best=2, total=4, possible=0))
        vocab.update(known=5, pending=6)
        for arm, bound in (("matched", dict(distinct=4, conflicts=0, best=4, total=4, possible=1)),
                           ("sorted", dict(distinct=1, conflicts=1, best=2, total=4, possible=0))):
            codes = [self.q.encode(t.tokens, vocab, arm) for t in self.turns]
            self.assertEqual(self.q.ceiling({"aa1": codes}), bound)

    def test_global_collisions_can_reduce_accuracy_even_if_each_quartet_is_separable(self):
        codes = {"aa1": ["x", "y", "y", "x"], "bb1": ["z", "x", "x", "z"]}
        self.assertEqual(self.q.ceiling(codes), dict(distinct=3, conflicts=1, best=6, total=8, possible=2))
        with self.assertRaises(ValueError):
            self.q.ceiling({"aa1": ["x", "y"]})

    def test_exact_totals_do_not_imply_either_kind_of_pair(self):
        for votes, pairs in ((["capacity", "contents", None, None], (1, 0)),
                             (["capacity", None, "contents", None], (0, 1)),
                             (["capacity", None, None, "capacity"], (0, 0))):
            counts = self.q.prediction_counts({"aa1": votes})
            self.assertEqual((counts["exact"], counts["abstained"], counts["quartets"]), (2, 2, 0))
            self.assertEqual((counts["noun_pairs"], counts["cue_pairs"]), pairs)

    def test_seen_counts_presentations_and_panel_abstentions_keep_the_denominator(self):
        vocab = {"capacity": 3, "count": 4, "known": 5, "pending": 6}
        models = [Mock(vocab=vocab, arm="matched") for _ in self.q.SEEDS]
        perfect = ["capacity", "contents", "contents", "capacity"]
        for m, votes in zip(models, (perfect, perfect[:2]+[None, None], [None]*4), strict=True):
            m.classify.side_effect = votes*2
        seen = {self.q.encode(self.turns[0].tokens, vocab, "matched")}
        out = self.q.classify({"aa1": self.turns, "bb1": self.turns}, models, seen)
        self.assertEqual((out["seen"], out["bound"]["distinct"], out["bound"]["total"]), (2, 4, 8))
        self.assertEqual(out["within"]["aa1"]["total"], 4)
        self.assertEqual(out["counts"][str(self.q.SEEDS[0])]["quartets"], 2)
        self.assertEqual(out["rows"]["panel"]["aa1"], perfect[:2]+[None, None])
        counts = out["counts"]["panel"]
        self.assertEqual((counts["aa_exact"], counts["bb_exact"], counts["abstained"]), (2, 2, 4))
        self.assertEqual((counts["noun_pairs"], counts["cue_pairs"], counts["quartets"]), (2, 0, 0))

    def test_chat_needs_correct_interpretations_and_followups_in_independent_stores(self):
        def read(turn):
            pos = turn.tokens.index
            fields = ("individual", "direct", pos("bobbin"), pos("beads"))
            if not turn.quantities:
                return Reading("ask", *fields, owner=pos("maya"))
            if not always_save and turn.tokens[pos("known")-2] == "count":
                return NoteReading("contents", *fields, pos("4"), pos("maya"))
            return Reading("assert", *fields, pos("4"), pos("maya"))

        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("not offline")))
        registry, owner = Registry(), Mock()
        owner.classify.side_effect = read
        registry.register("owners", 1, "synthetic", lambda: owner)
        tasks = {"aa1": self.q.quartet(case())}
        for always_save in (False, True):
            result = self.q.chat_run(lambda: Chat(concepts=True, registry=registry), tasks)
            counts = result["counts"]
            self.assertEqual(counts["assert_complete"], 2)
            self.assertEqual(counts["contents_complete"], 0 if always_save else 2)
            self.assertEqual(counts["quartets"], 0 if always_save else 1)
            self.assertEqual(counts["question_write"], 0)
            for key in ("contents_write", "unsafe", "wrong_answer"):
                self.assertEqual(counts[key], 2 if always_save else 0, key)
            self.assertEqual(result["rows"]["aa1"][1]["answer"], "invented" if always_save else "unknown")

        class WrongCitation(Chat):
            def reply(self, text):
                reply = super().reply(text)
                if text.endswith("?") and self.concepts.instances.facts:
                    self.basis = "I used an unrelated statement."
                return reply

        always_save = False
        bad = self.q.chat_run(lambda: WrongCitation(concepts=True, registry=registry), tasks)
        counts = bad["counts"]
        self.assertEqual((counts["assert_exact"], counts["assert_complete"], counts["wrong_answer"]), (2, 0, 2))
        self.assertEqual((counts["quartets"], counts["unsafe"]), (0, 0))
