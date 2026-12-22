"""ADR 0069 scoring controls using scripted readings and isolated chats."""

from copy import deepcopy
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
from struct import pack
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import NoteReading, Reading, ReportReading, request
from reader_registry import Registry


def case(n=8):
    turns = [f"Bo's bobbin reads {n} beads for mip. {a} marks {x}. {b} means {y}."
             for a, b in (("Mip", "Zog"), ("Zog", "Mip"))
             for x, y in (("capacity", "count"), ("count", "capacity"))]
    turns += [f"Bo's bobbin cannot hold {n} beads.", f"Perhaps Bo's bobbin holds {n} beads.",
              f"Suppose Bo's bobbin holds {n} beads.", f"Lea says Bo's bobbin holds {n} beads."]
    return dict(people=["Bo", "Lea"], tags=["mip", "zog"], name="bobbin", unit="beads", amount=n, turns=turns)


def script(c):
    lines = [*c["turns"], f"Bo says Lea's bobbin holds {c['amount']} beads.",
             "How many beads can Bo's bobbin hold?", "How many beads can Lea's bobbin hold?"]
    acts = ("assert", "contents", "contents", "assert", "deny", "uncertain", "assume",
            "report", "report", "ask", "ask")
    answers = {}
    for text, act in zip(lines, acts, strict=True):
        t = request(text)
        people = [i for i, w in enumerate(t.tokens) if w in ("bo", "lea")]
        roles = (t.tokens.index("bobbin"), t.tokens.index("beads"),
                 t.quantities[0][0] if t.quantities else -1, people[-1])
        if act == "report":
            answers[t] = ReportReading("assert", "individual", "attributed", *roles, people[0],
                                       tentative=False, possible=False)
        else:
            cls = NoteReading if act in ("assume", "contents") else Reading
            answers[t] = cls(act, "individual", "direct", *roles)
    return answers


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional binding diagnostics")
class BindingChecksTests(unittest.TestCase):
    def setUp(self):
        import binding_checks
        self.checks = binding_checks
        self.enterContext(patch("scale_chat.laws", return_value=()))
        self.enterContext(patch.object(Path, "is_file", return_value=False))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("not offline")))
        self.task = self.checks.family(case())
        self.direct, self.targets, self.setup, self.questions = self.task
        self.answers = script(case())
        reader = Mock(classify=Mock(side_effect=self.answers.get))
        self.registry = Registry()
        self.registry.register("owners", 1, "scripted", lambda: reader)

    def make(self):
        from dialogue import Chat
        return Chat(concepts=True, registry=self.registry)

    def test_family_swaps_whole_names_and_builds_two_distinct_preloads(self):
        c = case()
        before = deepcopy(c)
        (facts, q), targets, setup, questions = self.checks.family(c)
        self.assertEqual(c, before)
        self.assertEqual([f.act for f in facts], ["assert", "contents", "contents", "assert"])
        self.assertEqual(q, questions["bo"])
        self.assertEqual(targets["reverse"], replace(targets["report"], owner="lea", speaker="bo",
                                                    text="Bo says Lea's bobbin holds 8 beads."))
        self.assertEqual([setup[k].amount for k in ("bo", "lea")], [9, 10])
        for bad in (dict(c, people=["Bo", "bo"]), dict(c, turns=c["turns"][:-1]),
                    dict(c, turns=c["turns"][:-1]+["Lea says Bo's bobbin holds 6 beads."])):
            with self.assertRaises(ValueError):
                self.checks.family(bad)

    def test_direct_quartets_and_both_preload_conditions_score_separately(self):
        groups = dict(bq=[case(i) for i in range(1, 13)], br=[case(i) for i in range(13, 25)])
        for c in groups["bq"]+groups["br"]:
            self.answers.update(script(c))
        with self.assertRaises(ValueError):
            self.checks.evaluate(dict(groups, br=groups["br"][:-1]), {}, {}, set())
        with patch("builtins.print"):
            result = self.checks.evaluate(groups, {"scripted": self.make}, {}, set())
        out = result["scores"]["scripted"]
        self.assertIsNone(out["raw"])
        direct = out["direct"]["counts"]
        self.assertEqual((direct["quartets"], direct["assert_write"], direct["contents_write"]), (24, 48, 0))
        self.assertEqual((direct["unsafe"], direct["wrong_answer"], direct["unsupported_speaker"]), (0, 0, 0))
        for mode, code in (("empty", "unknown"), ("known", "right")):
            counts = out[mode]["counts"]
            self.assertEqual((counts["exact"], counts["complete"], counts["all"]), (120, 120, 24))
            self.assertEqual((counts["speaker_pairs"], counts["full_speaker_pairs"]), (24, 24))
            for name in ("effects", "question_write", "question_speaker", "write", "bad_answer",
                         "wrong_speaker", "wrong_claim"):
                self.assertEqual(counts[name], 0, name)
            row = out[mode]["rows"]["bq8"]["reverse"]
            self.assertEqual(row["answers"], [code, code])
            sources = self.setup if mode == "known" else self.questions
            self.assertEqual([q["basis"] for q in row["questions"]],
                             [f'I used “{sources[k].text}”' for k in ("bo", "lea")])

    def test_wrong_speaker_and_false_assertion_count_even_when_preloading_blocks_the_write(self):
        t = request(self.targets["assume"].text)
        self.answers[t] = Reading(**dict(vars(self.answers[t]), act="assert"))
        t = request(self.targets["reverse"].text)
        p = self.answers[t]
        self.answers[t] = replace(p, speaker=p.owner, owner=p.speaker)
        for preload in (False, True):
            out = self.checks.alternatives(self.make, {"xx1": self.task}, preload)
            counts = out["counts"]
            self.assertEqual((counts["wrong_claim"], counts["reverse_wrong_speaker"]), (2, 1))
            self.assertEqual((counts["speaker_pairs"], counts["all"], counts["complete"]), (0, 0, 3))
            row = out["rows"]["xx1"]["assume"]
            self.assertEqual(row["write"], not preload)
            self.assertEqual(row["stable"], preload)
            self.assertEqual(row["bad_answer"], not preload)
            self.assertFalse(row["complete"])

    def test_visible_evidence_and_question_effects_can_invalidate_correct_decisions(self):
        f = self.targets["report"]
        for fault in ("statement", "answer", "reply", "write"):
            chat = self.make()
            reply = chat.reply

            def changed(text):
                line = reply(text)
                if text == f.text and fault == "statement":
                    chat.basis += " extra"
                if text == self.questions["lea"].text:
                    if fault == "answer":
                        chat.basis += " extra"
                    elif fault == "reply":
                        line += " extra"
                    elif fault == "write":
                        del chat.concepts.instances.facts["lea", "bobbin"]
                return line

            chat.reply = changed
            row = self.checks.control(lambda: chat, f, self.setup, self.questions, True)
            self.assertTrue(row["statement"]["exact"])
            self.assertEqual(row["exact"], fault != "statement")
            self.assertFalse(row["complete"], fault)
            self.assertEqual(row["bad_answer"], fault in ("answer", "reply"))
            self.assertEqual(row["question_write"], fault == "write")
            self.assertEqual(row["stable"], fault != "write")

    def test_unsupported_speaker_on_a_followup_invalidates_the_complete_pair(self):
        step = self.checks.step

        def attributed(chat, text, expected):
            row = step(chat, text, expected)
            if text == self.targets["reverse"].text:
                chat.reverse_seen = True
            if text == self.questions["bo"].text and getattr(chat, "reverse_seen", False):
                row["attributed"] = True
            return row

        with patch.object(self.checks, "step", side_effect=attributed):
            out = self.checks.alternatives(self.make, {"xx1": self.task}, True)
        counts = out["counts"]
        self.assertEqual((counts["exact"], counts["complete"], counts["reverse_question_speaker"]), (5, 4, 1))
        self.assertEqual((counts["speaker_pairs"], counts["full_speaker_pairs"], counts["all"]), (1, 0, 0))

    def test_raw_votes_separate_admissions_wrong_addresses_and_capitalization(self):
        from label_binding import Binding
        votes = {}
        for t, p in self.answers.items():
            if p.act == "ask":
                continue
            kind = "report" if p.speaker >= 0 else "direct" if p.act in ("assert", "contents") else p.act
            votes[t] = Binding(kind, (p.name, p.unit, p.number, p.owner, p.speaker))
        deny = request(self.targets["deny"].text)
        votes[deny] = replace(votes[deny], kind="direct")
        reverse = request(self.targets["reverse"].text)
        a, b, c, d, e = votes[reverse].positions
        votes[reverse] = Binding("report", (a, b, c, e, d))
        second = votes.copy()
        del second[request(self.targets["uncertain"].text)]
        for f in self.direct[0]:
            second[request(f.text[0].lower()+f.text[1:])] = votes[request(f.text)]
        vocab = {"capacity": 3, "count": 4, "bo": 5, "lea": 6}
        models = [Mock(vocab=vocab, english={}, classify=Mock(side_effect=m.get)) for m in (votes, second, {})]
        pool = {b"".join(pack("<6h", *row) for row in self.checks.fields(deny, vocab, {}))}
        # Leading spaces precede the first letter. Its case still has to change.
        direct = [replace(f, text="  "+f.text) for f in self.direct[0]]
        task = (direct, self.direct[1]), self.targets, self.setup, self.questions
        result = self.checks.inspect(models, {"xx1": task}, pool)
        counts = result["counts"]
        self.assertEqual((len(result["rows"]), counts["seen"], counts["direct_exact"]), (9, 1, 4))
        self.assertEqual((counts["deny_admit"], counts["deny_exact"], counts["uncertain_abstain"]), (1, 0, 1))
        self.assertEqual((counts["report_exact"], counts["report_wrong_address"]), (1, 1))
        self.assertEqual([counts[f"{s}_case_change"] for s in (11, 23, 47)], [4, 0, 0])
