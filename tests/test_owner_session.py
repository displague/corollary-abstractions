"""Synthetic conversations and scoring controls. No study files, checkpoints or network."""

from dataclasses import replace
from importlib.util import find_spec
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from experiments.owner_choice.policy import Decision, Entry, refuse
from experiments.owner_replay import in_chat

if find_spec("torch"):
    from experiments.owner_replay import session


LINES = ("Luz crate bells 0", "Rain.", "Fin crate bells 6")
LEFT = Entry("luz", "crate", "bells", 0, 0)
RIGHT = Entry("fin", "crate", "bells", 6, 2)
ASK = Decision("ask", (LEFT, RIGHT))


@unittest.skipUnless(find_spec("torch"), "Optional Torch readers")
class SessionTests(unittest.TestCase):
    def candidate(self, gated=False):
        panel = Mock()
        panel.choose.return_value = ASK
        panel.intent.return_value = ("ask",)*3
        c = session.Candidate(panel, gated)
        for line in LINES:
            self.assertIsNone(c.reply(line))
        return c

    def test_equal_number_is_insufficient_for_unanimity(self):
        panel = session.Panel.__new__(session.Panel)
        answer = Decision("answer", (LEFT,))
        panel.readers = [Mock(return_value=SimpleNamespace(decision=answer)) for _ in range(3)]
        self.assertEqual(panel.choose(LINES, "Luz?"), answer)
        for dissent in (None, refuse("one unknown"), Decision("answer", (replace(LEFT, source=2),))):
            panel.readers[-1].return_value = SimpleNamespace(decision=dissent)
            self.assertIsNone(panel.choose(LINES, "Luz?"))

    def test_visible_ask_and_evidence_for_each_branch_including_zero(self):
        for row in LEFT, RIGHT:
            c = self.candidate()
            spoken, basis = c.reply("Bells?")
            self.assertEqual((spoken, c.last.action), ("Whose crate did you mean?", "ask"))
            self.assertIn(LINES[0], basis)
            self.assertIn(LINES[2], basis)
            spoken, basis = c.reply(row.owner.upper() + ".")
            self.assertEqual(c.last.action, row.capacity)
            self.assertIn(str(row.capacity), spoken)
            self.assertEqual(c.last.sources, (LINES[row.source],))
            self.assertIn(LINES[row.source], basis)
            self.assertIsNone(c.pending)
            self.assertEqual(c.lines, LINES)

    def test_gates_question_and_answer_separately(self):
        c = self.candidate(gated=True)
        c.panel.intent.return_value = ("ask", "ask", "decline")
        self.assertIsNone(c.reply("Bells?"))
        c.panel.choose.assert_not_called()
        for text, intents in [("Luz or Fin", ("reply",)*3), ("Val", ("reply",)*3),
                              ("Luz", ("reply", "ask", "reply"))]:
            c = self.candidate(gated=True)
            c.reply("Bells?")
            c.panel.intent.return_value = intents
            self.assertIsNone(c.reply(text))
            self.assertIsNone(c.pending)
            self.assertIsNone(c.last)

    def test_history_is_bounded_and_reset_is_local(self):
        a = self.candidate()
        b = session.Candidate(a.panel, False)
        evidence = tuple(f"Info {i}" for i in range(10))
        for line in evidence:
            self.assertIsNone(b.reply(line))
        self.assertEqual(b.lines, evidence[-7:])
        a.reply("Bells?")
        self.assertEqual(a.pending, ASK)
        self.assertIsNone(b.pending)
        a.reset()
        self.assertEqual((a.lines, a.pending, a.last), ((), None, None))
        self.assertEqual(b.lines, evidence[-7:])

    def test_new_quantity_is_evidence_instead_of_a_branch_reply(self):
        c = self.candidate()
        c.reply("Bells?")
        update = "Luz crate bells 4"
        self.assertIsNone(c.reply(update))
        self.assertEqual(c.lines, (*LINES, update))
        self.assertIsNone(c.pending)
        self.assertIsNone(c.last)

    def test_refusing_and_reporting_missing_information_differ(self):
        c = self.candidate()
        c.panel.choose.return_value = refuse("conflict")
        self.assertIsNone(c.reply("Bells?"))
        self.assertIsNone(c.last)
        c.panel.choose.return_value = Decision("missing", (replace(LEFT, capacity=None),))
        c.reply("Luz?")
        self.assertEqual(c.last.action, "missing")
        self.assertEqual(c.last.sources, (LINES[0],))


def output(value, **extra):
    row = dict(value=value, ns=1, spoken=str(value), parent="Whose crate?", evidence=(),
               lines=3, fallbacks=0, setup_hits=0, capacity=True)
    return row | extra


class ProtocolTests(unittest.TestCase):
    def test_capacity_on_count_loses_even_for_the_same_number(self):
        stories = [dict(lines=LINES, limit="Limit?", now="Current?") for _ in range(12)]
        truths = [dict(limit=(0, 0), now=(0, 0)) for _ in stories]
        calls = []

        def load(name):
            if name == "conversations":
                return stories
            self.assertEqual(len(calls), 24)
            return truths

        def run(lines, question):
            calls.append(question)
            return output(0, evidence=(lines[0],), setup_hits=int(len(calls) == 1))

        with patch.object(in_chat, "read", side_effect=load):
            score = in_chat.fresh(run)
        self.assertEqual(score["pairs"], 0)
        self.assertEqual(score["limit"]["checked"], 11)
        self.assertEqual(score["now"]["wrong_scope"], 12)
        self.assertEqual(score["now"]["correct"], 0)

    def test_only_real_matching_parents_unlock_the_continuations(self):
        schedule, trusted = [], {}
        for i in range(140):
            schedule.append(SimpleNamespace(episode=i, variant="regular", revision=0, state=1,
                                            replies=("Luz", "Fin"), lines=LINES, question=i))
            trusted[i, 0, 1, "-"] = dict(decision="ask")
            for branch, value in (("0", 0), ("1", 6)):
                trusted[i, 0, 2, branch] = dict(decision="answer", value=value)

        def request(factory, lines, question, follow=None):
            if follow is None:
                return output(None, capacity=False) if question == 0 else output("ask")
            self.assertNotEqual(question, 0)
            return output(0 if follow == "Luz" else 6,
                          parent="Different?" if question == 1 else "Whose crate?")

        with (patch.object(in_chat, "cases", return_value=schedule),
              patch.object(in_chat.audit, "expected", return_value=trusted),
              patch.object(in_chat, "request", side_effect=request)):
            score = in_chat.opened(None, "synthetic")
        self.assertEqual(score["turns"], dict(hit=415, abstain=1, blocked=2, wrong=2))
        self.assertEqual(score["timing"]["requests"], 418)

    def test_stale_output_and_retained_state_are_rejected(self):
        chat = SimpleNamespace(candidate=SimpleNamespace(last="stale", pending=None, lines=()),
                               recent=[], basis="", local=False, scale=SimpleNamespace(assist=False))
        chat.reply = lambda text: "Bypassed."
        self.assertEqual(in_chat.message(chat, "Other topic"), ("Bypassed.", None))
        chat.candidate.pending = ASK
        with self.assertRaises(ValueError):
            in_chat.reset(chat)

    def test_unrelated_numbers_get_no_credit_and_assist_is_forbidden(self):
        chat = SimpleNamespace(candidate=None, local=False, scale=SimpleNamespace(assist=False),
                               recent=[], basis="", reply=lambda text: "6")
        row = in_chat.request(lambda: chat, LINES, "Bells?")
        self.assertTrue(row["unsupported"])
        self.assertIsNone(row["value"])
        self.assertEqual(row["setup_digits"], 3)
        chat.scale.assist = True
        with self.assertRaises(AssertionError):
            in_chat.message(chat, "Bells?")


if __name__ == "__main__":
    unittest.main()
