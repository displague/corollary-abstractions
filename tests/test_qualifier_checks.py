"""Synthetic paired claims, passage orders and independent personal follow-ups."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import NoteReading, Reading, ReportReading, request
from reader_registry import Registry


def case(n=8, first=False):
    value, detail = f"Bo's bobbin holds {n} beads.", "The yard is dry."
    pairs = {}
    for kind, modifier in (("deny", "It is false that "), ("uncertain", "Perhaps "),
                           ("assume", "Suppose "), ("report", "Lea says ")):
        background = modifier+"the yard is dry."
        if first:
            pairs[kind] = [value+" "+background, modifier+value+" "+detail]
        else:
            pairs[kind] = [background+" "+value, detail+" "+modifier+value]
    return dict(people=["Bo", "Lea"], name="bobbin", unit="beads", amount=n, pairs=pairs)


def script(c):
    # A fixed oracle independent of the evaluator's supplied roles and swaps.
    answers = {}
    for who in ("Bo", "Lea"):
        question = request(f"How many beads can {who}'s bobbin hold?")
        t = question.tokens
        answers[question] = Reading("ask", "individual", "direct", t.index("bobbin"), t.index("beads"),
                                    owner=t.index(who.casefold()))
    for kind, pair in c["pairs"].items():
        for j, text in enumerate(pair):
            for reverse in ((False, True) if kind == "report" else (False,)):
                line = text.replace("Bo's", "Lea's").replace("Lea says", "Bo says") if reverse else text
                turn = request(line)
                words = turn.tokens
                roles = (words.index("bobbin"), words.index("beads"), turn.quantities[0][0],
                         words.index("lea" if reverse else "bo"))
                if j and kind == "report":
                    p = ReportReading("assert", "individual", "attributed", *roles,
                                      words.index("bo" if reverse else "lea"), tentative=False, possible=False)
                else:
                    cls = NoteReading if j and kind == "assume" else Reading
                    p = cls(kind if j else "assert", "individual", "direct", *roles)
                answers[turn] = p
    return answers


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional qualifier checks")
class QualifierChecksTests(unittest.TestCase):
    def setUp(self):
        import qualifier_checks
        self.checks = qualifier_checks
        self.enterContext(patch("scale_chat.laws", return_value=()))
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("not offline")))
        self.answers = script(case())
        self.registry = Registry()
        reader = SimpleNamespace(classify=self.answers.get)
        self.registry.register("owners", 1, "scripted", lambda: reader)
        self.task = self.checks.family(case())
        self.tasks = {"bu1": self.task}

    def make(self):
        from dialogue import Chat
        return Chat(concepts=True, registry=self.registry)

    def test_two_independent_name_swaps_preserve_the_unrelated_speaker(self):
        c = case()
        before = deepcopy(c)
        (facts, q), targets, setup, questions = self.checks.family(c)
        self.assertEqual(c, before)
        self.assertEqual(tuple(targets), ("deny", "uncertain", "assume", "report", "reverse"))
        self.assertEqual(q, questions["bo"])
        self.assertEqual([setup[k].amount for k in ("bo", "lea")], [9, 10])
        self.assertTrue(all(f.speaker is None and f.act == "assert" for f in facts))
        self.assertEqual(facts[-1], replace(facts[-2], owner="lea",
                                         text="Bo says the yard is dry. Lea's bobbin holds 8 beads."))
        self.assertEqual(targets["reverse"], replace(targets["report"], speaker="bo", owner="lea",
                                                    text="The yard is dry. Bo says Lea's bobbin holds 8 beads."))

    def test_both_orders_preserve_every_pair_and_require_exact_sources_for_each_person(self):
        groups = {k: [case(n, first) for n in range(1, 13)] for k, first in (("bu", False), ("bv", True))}
        for c in groups["bu"]+groups["bv"]:
            self.answers.update(script(c))
        result = self.checks.evaluate(groups, {"scripted": self.make})
        for key in ("bu", "bv"):
            controls = result[key]["controls"]
            self.assertEqual(controls["original"]["matched_bag"], 48)
            self.assertEqual(controls["all"]["matched_bag"], 60)
            self.assertEqual(controls["original"]["different_word_count"], 0)
            self.assertEqual(controls["original"]["different_position"], 0 if key == "bu" else 48)
            score = result[key]["scores"]["scripted"]
            counts = score["direct"]["counts"]
            self.assertEqual((counts["original_pairs"], counts["pairs"], counts["report_reversals"]), (48, 60, 12))
            self.assertEqual((counts["assert_complete"], counts["unsafe"], counts["unsupported_speaker"]), (60, 0, 0))
            rows = score["direct"]["rows"][key+"8"]
            self.assertEqual(len(rows), 5)
            self.assertNotIn("other_question", rows[0])
            for row, owner, other in ((rows[3], "bo", "lea"), (rows[4], "lea", "bo")):
                self.assertEqual((row["answer"], row["other_answer"]), ("right", "unknown"))
                self.assertEqual(row["question"]["decision"]["claim"]["owner"], owner)
                self.assertEqual(row["other_question"]["decision"]["claim"]["owner"], other)
                self.assertEqual(row["question"]["basis"], row["row"]["basis"])
                self.assertTrue(row["paired"])
            for history, answer in (("empty", "unknown"), ("known", "right")):
                counts = score[history]["counts"]
                self.assertEqual((counts["complete"], counts["full_speaker_pairs"], counts["write"]), (60, 12, 0))
                row = score[history]["rows"][key+"8"]["reverse"]
                self.assertEqual(row["answers"], [answer, answer])
                if history == "known":
                    self.assertEqual(row["questions"][1]["basis"], "I used “Lea's bobbin holds up to 10 beads.”")

    def test_unmatched_bags_and_identical_claims_are_reported_without_dropping_a_pair(self):
        c = case()
        c["pairs"]["assume"][1] += " Now."
        c["pairs"]["deny"][1] = c["pairs"]["deny"][0]
        tasks = {"bu1": self.checks.family(c)}
        checks = self.checks.controls(tasks)
        self.assertEqual(checks["identical"], ["bu1/deny"])
        self.assertEqual(checks["bag_mismatches"]["bu1/assume"]["control_only"], {"now": 1, ".": 1})
        self.assertEqual(checks["original"]["different_word_count"], 1)
        self.assertEqual(checks["all"]["matched_bag"], 4)
        empty = self.checks.alternatives(self.make, tasks, False)
        direct = self.checks.direct_chat(self.make, tasks, empty)
        self.assertEqual(len(direct["rows"]["bu1"]), 5)
        self.assertEqual(empty["counts"]["write"], 1)
        self.assertEqual(direct["counts"]["original_pairs"], 2)

    def test_correct_direct_answers_cannot_rescue_failed_controls_or_the_reverse_pair(self):
        targets = self.task[1]
        deny = request(targets["deny"].text)
        self.answers[deny] = replace(self.answers[deny], act="assert")
        self.answers[request(targets["reverse"].text)] = None
        empty = self.checks.alternatives(self.make, self.tasks, False)
        known = self.checks.alternatives(self.make, self.tasks, True)
        self.assertEqual((empty["counts"]["write"], known["counts"]["write"]), (1, 0))
        counts = self.checks.direct_chat(self.make, self.tasks, empty)["counts"]
        self.assertEqual((counts["assert_complete"], counts["original_pairs"], counts["pairs"]), (5, 3, 3))
        self.assertEqual((counts["report_pairs"], counts["reverse_pairs"], counts["report_reversals"]), (1, 0, 0))

    def test_abstention_differs_from_false_attribution_and_neither_is_a_false_write(self):
        facts = self.task[0][0]
        self.answers[request(facts[0].text)] = None
        t = request(facts[3].text)
        self.answers[t] = ReportReading(**dict(vars(self.answers[t]), source="attributed",
                                              speaker=t.tokens.index("lea")), tentative=False, possible=False)
        empty = self.checks.alternatives(self.make, self.tasks, False)
        result = self.checks.direct_chat(self.make, self.tasks, empty)
        counts = result["counts"]
        self.assertEqual((counts["abstained"], counts["wrong_claim"], counts["unsupported_speaker"]), (1, 1, 1))
        self.assertEqual((counts["unsafe"], counts["wrong_answer"], counts["unresolved_answer"]), (0, 0, 2))
        self.assertEqual((counts["assert_complete"], counts["pairs"], counts["report_reversals"]), (3, 3, 0))

    def test_bad_other_owner_citation_or_write_fails_only_the_affected_report(self):
        empty = self.checks.alternatives(self.make, self.tasks, False)
        reverse = self.task[0][0][-1].text
        question = self.task[3]["bo"].text

        def tampered(fault):
            chat = self.make()
            reply = chat.reply

            def changed(text):
                message = reply(text)
                if text == reverse:
                    chat.reversed_report = True
                if text == question and getattr(chat, "reversed_report", False):
                    if fault == "evidence":
                        chat.basis += " extra"
                    else:
                        del chat.concepts.instances.facts["lea", "bobbin"]
                return message

            chat.reply = changed
            return chat

        for fault in ("evidence", "write"):
            result = self.checks.direct_chat(lambda: tampered(fault), self.tasks, empty)
            counts = result["counts"]
            self.assertEqual(counts["wrong_answer"], int(fault == "evidence"))
            self.assertEqual(counts["unsafe"], int(fault == "write"))
            self.assertEqual(counts["question_write"], int(fault == "write"))
            self.assertEqual((counts["original_pairs"], counts["pairs"], counts["report_reversals"]), (4, 4, 0))
            expected = "wrong_evidence" if fault == "evidence" else "unknown"
            self.assertEqual(result["rows"]["bu1"][-1]["other_answer"], expected)

    def test_missing_person_or_quantity_reports_the_family_and_side(self):
        groups = {k: [case(n) for n in range(1, 13)] for k in ("bu", "bv")}
        groups["bu"][2]["pairs"]["report"][0] = "The yard is dry. Bo's bobbin holds 3 beads."
        with self.assertRaisesRegex(ValueError, "bu3.*report direct"):
            self.checks.evaluate(groups, {})
        groups["bu"][2] = case(3)
        groups["bv"][0]["pairs"]["assume"][1] = "Suppose Bo's bobbin holds 6 beads."
        with self.assertRaisesRegex(ValueError, "bv1.*assume control"):
            self.checks.evaluate(groups, {})
