"""Synthetic word lessons and controlled reader votes. No checkpoints required."""

from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from owned import request
from report_vocabulary import ACTIONS, Lesson


@unittest.skipUnless(find_spec("torch"), "optional lesson reader")
class LessonReaderTests(unittest.TestCase):
    def setUp(self):
        import torch
        from lesson_reader import Reader
        self.turn = request("Brams means thinks.")
        with torch.random.fork_rng(devices=[]):
            self.model = Reader({"means": 3, ".": 4}, {"says", "thinks"}).eval()

    def scores(self, act="teach", stance=.901, first=.751, second=.751):
        import torch
        # One competing action or token per prediction fixes the softmax probabilities.
        odds = torch.logit(torch.tensor([stance, first, second]))
        logits = torch.full((1, len(ACTIONS)), -100.)
        logits[0, (ACTIONS.index(act)+1) % len(ACTIONS)] = 0.
        logits[0, ACTIONS.index(act)] = odds[0]
        links = torch.full((1, len(self.turn.tokens), 2), -100.)
        links[0, 1, :] = 0.
        links[0, 0, 0], links[0, 2, 1] = odds[1], odds[2]
        return logits, links

    def classify(self, scores):
        with patch.object(self.model, "forward", return_value=scores):
            return self.model.classify(self.turn)

    def test_teaching_requires_confidence_in_stance_and_each_address(self):
        self.assertEqual(self.classify(self.scores()), Lesson("teach", 0, 2))
        for field in ("stance", "first", "second"):
            with self.subTest(field=field):
                low = .899 if field == "stance" else .749
                self.assertIsNone(self.classify(self.scores(**{field: low})))

    def test_nonteaching_votes_require_confident_stance_only(self):
        for act in ("question", "report", "deny", "uncertain", "other"):
            with self.subTest(act=act):
                self.assertEqual(self.classify(self.scores(act, first=.5, second=.5)), Lesson(act))
                self.assertIsNone(self.classify(self.scores(act, stance=.899)))

    def test_nonfinite_output_in_either_head_abstains(self):
        for head in (0, 1):
            for value in (float("nan"), float("inf"), -float("inf")):
                with self.subTest(head=head, value=value):
                    scores = self.scores()
                    scores[head].view(-1)[0] = value
                    self.assertIsNone(self.classify(scores))

    def test_masked_spellings_keep_suffix_and_case_but_cannot_encode_different_labels(self):
        from lesson_reader import encode
        from train_lessons import prepare
        other = request("Quors means says.")
        target = (ACTIONS.index("teach"), 0, 2)
        rows = {self.turn: target, other: target}
        vocab, (ids, suffix, caps, labels) = prepare(rows, "cpu")
        self.assertEqual(set(vocab), {"means", "."})
        self.assertEqual(encode(self.turn, vocab), encode(other, vocab))
        self.assertEqual(labels.tolist(), [list(target)])
        self.assertEqual(ids[0, :4].tolist(), [1, vocab["means"], 1, vocab["."]])
        self.assertEqual(suffix[0, :4].tolist(), [1, 1, 1, 0])
        self.assertEqual(caps[0, :4].tolist(), [1, 0, 0, 0])
        rows[other] = (ACTIONS.index("deny"), -100, -100)
        with self.assertRaisesRegex(ValueError, "after masking"):
            prepare(rows, "cpu")


@unittest.skipUnless(find_spec("torch"), "optional lesson panel")
class LessonPanelTests(unittest.TestCase):
    def setUp(self):
        from lesson_reader import Panel
        self.readers = [Mock(familiar=frozenset(("says", "thinks"))) for _ in range(3)]
        self.panel = Panel(self.readers)
        self.turn = request("Brams means thinks.")

    def test_teaching_requires_unanimity_on_the_complete_lesson(self):
        lesson = Lesson("teach", 0, 2)
        for reader in self.readers:
            reader.classify.return_value = lesson
        self.assertEqual(self.panel.classify(self.turn), lesson)
        for vote in (None, Lesson("question"), Lesson("teach", 1, 2), Lesson("teach", 0, 1)):
            with self.subTest(vote=vote):
                self.readers[2].classify.return_value = vote
                self.assertIsNone(self.panel.classify(self.turn))

    def test_nonadoption_requires_a_majority(self):
        votes = (Lesson("report"), Lesson("question"), Lesson("teach", 0, 2))
        for reader, vote in zip(self.readers, votes, strict=True):
            reader.classify.return_value = vote
        self.assertIsNone(self.panel.classify(self.turn))
        self.readers[1].classify.return_value = votes[0]
        self.assertEqual(self.panel.classify(self.turn), votes[0])

    def test_readers_must_agree_on_external_vocabulary(self):
        from lesson_reader import Panel
        self.readers[1].familiar = frozenset(("says",))
        with self.assertRaisesRegex(ValueError, "external vocabularies"):
            Panel(self.readers)


@unittest.skipUnless(find_spec("torch"), "optional paired trial")
class ReversedWorlds(unittest.TestCase):
    def test_reports_stay_identical_while_only_the_tentative_flag_changes(self):
        from lesson_trial import events, lessons
        c = dict(name="vidlet", unit="beads", people=["Amy", "Bo"], limits=[5, 6, 7, 8],
                 verbs=["brels", "tleks"], lessons=["Brels means says.", "Tleks means thinks."],
                 turns=[""]*2 + ["Bo brels Amy's vidlet can hold 7 beads.",
                                 "Bo's vidlet can hold 7 beads, Amy brels.",
                                 "Bo brels Amy's vidlet might hold 7 beads.",
                                 "Bo's vidlet might hold 7 beads, Amy brels."] + [""]*5)
        self.assertEqual([e.evidence for e in lessons(c, 1)],
                         ["Tleks means says.", "Brels means thinks."])
        for world in (0, 1):
            targets = list(events(c, world))[2:10]
            opposite = list(events(c, 1-world))[2:10]
            self.assertEqual(len(targets), 8)
            for i, ((a, flags, w), (b, flipped, u)) in enumerate(zip(targets, opposite, strict=True)):
                self.assertEqual((a.text, a.speaker, a.owner, w), (b.text, b.speaker, b.owner, u))
                self.assertEqual(flags, (not flipped[0], flipped[1]))
                self.assertEqual(flags[0], {e.word: e.familiar for e in lessons(c, world)}[w] == "thinks")
                self.assertEqual(flags[1], "might" in a.text)
                self.assertEqual(a.speaker, "amy" if i % 2 else "bo")
                self.assertEqual(a.act, "uncertain" if any(flags) else "assert")
