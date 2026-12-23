"""Source and predicate addresses travel together, independent of noun fillers."""
from hashlib import sha256
import json
from random import Random
import unittest
from unittest.mock import Mock

from experiments.owner_choice import learn
from experiments.owner_replay import judges as study, judges_fit as fit, judges_score as score


class JudgmentAddresses(unittest.TestCase):
    def test_rendering_preserves_both_addresses_under_modifiers(self):
        binary = fit.examples("extended")
        factored = fit.examples("pointed")
        self.assertEqual(len(factored), 1256)
        self.assertEqual(factored, fit.examples("joint"))
        self.assertEqual(binary[:1000], factored[:1000])
        for seed in learn.SEEDS:
            a, b = Random(seed), Random(seed)
            for i, (r, s) in enumerate(zip(binary[1000:], factored[1000:], strict=True)):
                tokens, left = fit.render(r, a, factored=False)
                right_tokens, right = fit.render(s, b, factored=True)
                self.assertEqual(tokens, right_tokens)
                self.assertEqual(left[:2], right[:2])
                self.assertEqual(left[2:], [-100, -100])
                self.assertEqual(right[2] == 0, i % 4 < 2)
                if right[2]:
                    word = tokens[right[2]-1]
                    self.assertTrue(word.istitle() and len(word) == 8)
                self.assertEqual(tokens[right[3]-1], fit.observer_loss.CONTRASTS[(i//4) % 8][i % 2])
                self.assertEqual(s.act, fit.ACTS.index("judgment"))
                self.assertEqual(r.act, int(i % 4 != 0))
            self.assertEqual(a.getstate(), b.getstate())

    def test_only_user_with_resolved_positive_word_can_authorize_judgment(self):
        dictionary = Mock()
        tokens = ["We", "heard", "Someone"]

        def allow(speaker, predicate, act="judgment"):
            frame = study.Reading(act, 0, 0, speaker, predicate)
            return study.permits(frame, tokens, dictionary)

        for s, p in ((None, 2), (3, 2), (0, None), (0, 0), (0, -1), (0, 4)):
            self.assertFalse(allow(s, p))
        self.assertFalse(allow(0, 2, None))
        self.assertTrue(allow(None, None, "open"))
        dictionary.score.assert_not_called()
        for value in (None, 0, -1, 1):
            dictionary.score.return_value = value
            self.assertEqual(allow(0, 2), value == 1)
            dictionary.score.assert_called_with("heard", "minilm")

    def test_frozen_treatments_use_the_declared_examples(self):
        for name, pin in study.PINS.items():
            raw = (fit.DIRECTORY.parent/f"judges_{name}.json").read_text(encoding="utf8")
            self.assertEqual(sha256(raw.encode()).hexdigest(), pin)
            meta = json.loads(raw)
            self.assertEqual(meta["source"], fit.speech_fit.source.fit.fingerprint(fit.examples(name)))
            self.assertEqual(meta["lookup"], fit.method(name))
            self.assertEqual(meta["judgment_roles"], list(fit.ROLES))
            self.assertEqual(set(meta["weights"]), set(study.verbs.SINGLES))

    def test_all_writers_and_verb_exclusion(self):
        seen = set()
        for name in ("lexical", "fresh", "unseen"):
            source, file, pin = score.cohort(name)
            keys = score.live.read(file, pin)
            self.assertEqual(sum(map(sum, score.prior.check(source.rows(), keys))), 16)
            words = score.words(keys)
            self.assertTrue(words)
            if name == "unseen":
                self.assertFalse(seen & words)
            seen.update(words)
