"""Check capture coverage and reset isolation on real offline session state."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parents[1]/"experiments"
sys.path.insert(0, str(HERE))

from concepts import Proposal
from dialogue import Chat
import lesson_worker as worker
from owned import Reading
from reader_registry import Registry
from report_vocabulary import Entry, Lesson, Pending
import system_worker as base


def session():
    owner = Mock()
    owner.classify.return_value = Reading("assert", "individual", "attributed", 5, 8, 7, 2, 0)
    teacher = Mock(familiar=frozenset(("says", "thinks")))
    teacher.classify.side_effect = lambda turn: (Lesson("teach", 0, 2) if turn.tokens[0] == "vreks"
                                                 else Lesson("other"))
    backup = Mock()
    backup.classify.return_value = Proposal("pass")
    registry = Registry()
    for name, model in (("concepts", backup), ("owners", owner), ("report_vocabulary", teacher)):
        registry.register(name, 1, "supplied", lambda m=model: m)
    return Chat(concepts=True, registry=registry)


class LessonCaptureTests(unittest.TestCase):
    def test_persistent_action_binding_invalidates_reset(self):
        from types import SimpleNamespace
        chat = session()
        chat.candidate = SimpleNamespace(link={"decision": "stale", "start": 3})
        self.assertEqual(worker.snapshot(chat)["candidate"]["link"]["start"], 3)
        with self.assertRaisesRegex(ValueError, "candidate.link"):
            worker.capture_reset(chat, reset=lambda _: 1)

    def test_actual_lesson_and_lookup_preserve_original_driver_rows(self):
        histories = [["Vreks means thinks.", "Bo vreks Amy's vidlet holds 7 beads.", "Why?"],
                     ["Bo vreks Amy's vidlet holds 7 beads."]]
        legacy = base.replay(session(), histories)
        capture = {"driver": base.replay}
        observed = worker.replay(session(), histories, capture)
        self.assertEqual([row[2:] for row in legacy], [row[2:] for row in observed])
        a, b = capture["lesson_trace"]
        self.assertEqual(a["turns"][0]["state"]["vocabulary"]["entries"]["vreks"],
                         dict(word="vreks", familiar="thinks", evidence=histories[0][0]))
        lesson = a["turns"][0]["events"][0]
        self.assertEqual(lesson["kind"], "lesson")
        self.assertEqual(lesson["proposal"]["act"], "teach")
        self.assertEqual(lesson["accepted"]["vreks"]["familiar"], "thinks")
        match, = [event for event in a["turns"][1]["events"] if event["kind"] == "lesson_lookup"]
        self.assertEqual(match["input"]["tokens"][1], "vreks")
        self.assertEqual(match["output"]["tokens"][1], "thinks")
        self.assertEqual(match["match"][0], 1)
        self.assertEqual(b["reset"]["before"]["vocabulary"]["entries"]["vreks"]["familiar"], "thinks")
        self.assertEqual(b["reset"]["after"]["vocabulary"]["entries"], {})
        self.assertTrue(capture["final_reset"]["cleared"])
        json.dumps(capture["lesson_trace"], allow_nan=False)

    def test_actual_stale_vocabulary_pending_and_references(self):
        from reference_reader import Reading as ReferenceReading

        chat = session()
        mem = chat.concepts.instances
        mem.words.entries["vreks"] = Entry("vreks", "thinks", "Vreks means thinks.")
        mem.pending_word = Pending("Bo vreks Amy's vidlet holds 7 beads.", 1)
        chat.references.last = ReferenceReading(0, "third", "reported")
        _, evidence = worker.capture_reset(chat)
        self.assertTrue(evidence["before"]["vocabulary"]["entries"])
        self.assertTrue(evidence["before"]["instances"]["pending_word"])
        self.assertTrue(evidence["before"]["references"]["last"])
        self.assertFalse(worker.reset_residue(evidence["after"]))

    def test_missed_vocabulary_reset_detected_even_when_existing_check_passes(self):
        chat = session()
        chat.concepts.instances.words.entries["vreks"] = Entry("vreks", "thinks", "Vreks means thinks.")
        clear = chat._clear

        def faulty_clear():
            stale = chat.concepts.instances.words.entries.copy()
            clear()
            chat.concepts.instances.words.entries.update(stale)

        with patch.object(chat, "_clear", faulty_clear):
            # The existing worker's reset verifies the other state successfully.
            base.reset(chat)
            with self.assertRaisesRegex(ValueError, "vocabulary.entries"):
                worker.capture_reset(chat)

    def test_missing_final_reset_rejected(self):
        def missing_final(chat, histories):
            replies = []
            for lines in histories:
                elapsed = base.reset(chat)
                values = [chat.reply(line) for line in lines]
                replies.append((elapsed, [1]*len(lines), values, [None]*len(lines)))
            return replies

        with self.assertRaisesRegex(ValueError, "Incomplete lesson reset"):
            worker.replay(session(), [["Vreks means thinks."]], {"driver": missing_final})


if __name__ == "__main__":
    unittest.main()
