"""The target must never change the augmentation of a training sentence."""
from random import Random
import unittest

from experiments.owner_replay import opening_fit, speech, speech_fit as study, verbs


class SpeechTraining(unittest.TestCase):
    def test_second_act_cannot_override_a_review_or_an_unresolved_judgment(self):
        for act, user, other in (("review_limit", 0, 0), (None, 0, 0), ("now", None, 0),
                                 ("other", 1, 0), ("limit", 0, 2)):
            expected = verbs.Frame(act, 3, 4, user, other)
            decide = speech.Decision(lambda _: expected, lambda _: self.fail("bypassed guard"))
            self.assertIs(decide([]), expected)

    def test_only_change_the_act_when_eligible(self):
        original = verbs.Frame("other", None, 3, 0, 0)
        result = speech.Decision(lambda _: original, lambda _: True)([])
        self.assertEqual(result, verbs.Frame("now", None, 3, 0, 0))
        self.assertEqual(speech.Decision(lambda _: result, lambda _: False)([]), original)

    def test_exact_same_tokens_positions_and_draws(self):
        originals = list(study.source.examples())
        changed = []
        for name in study.ARMS:
            rows = study.examples(name)
            self.assertEqual(study.source.vocabulary(rows), study.source.vocabulary(originals))
            a, b = Random(23), Random(23)
            for old, new in zip(originals, rows, strict=True):
                self.assertEqual(old.supervised, new.supervised)
                expected, positions = opening_fit.render(old, a, context=True, modifiers=True)
                actual, labels = study.render(new, b, pointers=name != "alone")
                self.assertEqual(actual, expected)
                self.assertEqual(labels, positions if name != "alone" else [-100]*4)
                if new.act != int(old.act not in (0, 1)):
                    changed.append((name, new.text))
            self.assertEqual(a.getstate(), b.getstate())
        positive = [yes for source in study.source.fit.commitment.OPENED
                    for yes, _ in study.source.fit.commitment.pairs(source)]
        self.assertEqual(len(positive), 48)
        self.assertEqual(changed, [(name, s) for name in ("restored", "alone") for s in positive])
