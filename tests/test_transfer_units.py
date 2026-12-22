"""ADR 0090 synthetic controls. No saved checkpoints or evaluation cases."""

from collections import Counter
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


if importlib.util.find_spec("torch"):
    import torch

    experiments = Path(__file__).resolve().parents[1] / "experiments"
    with patch.object(sys, "path", [str(experiments), *sys.path]):
        import transfer_units as units


GIFT = ("Yendri gave Torval 12 plorps.", (1, 0, 2, 3, 4, -1))
QUESTION = (2, -1, -1, -1, -1, 0)


def vote(index):
    return Mock(predict=Mock(return_value=index))


@unittest.skipUnless(importlib.util.find_spec("torch"), "requires torch")
class RequestedUnitsTest(unittest.TestCase):
    def test_unresolved_target_blocks_implicit_continuation(self):
        ledger = units.UnitLedger((vote(units.IMPLICIT),))
        ledger.apply(*GIFT)
        self.assertEqual(ledger.apply("Nive stamps?", QUESTION).status, "unresolved")
        self.assertEqual(ledger.apply("Torval?", QUESTION).status, "unresolved")
        self.assertEqual(len(ledger.events), 1)

    def test_training_labels_leave_out_noun_spellings(self):
        rows = units.generated()
        self.assertEqual(units.fingerprint(rows),
                         "f7c2e6e9f6474274525a638438ee667564fa7ddbbb9d82413a6a154c9a7d85c0")
        labels = Counter(min(p, 0) for _, p in rows)
        self.assertEqual(labels, {0: 1792, units.IMPLICIT: 1024, units.REJECT: 256})
        vocab = units.grammar()
        for raw, label in rows:
            if label >= 0:
                noun = units.tokens(raw)[label]
                self.assertTrue(noun.isalpha())
                self.assertNotIn(noun.lower(), vocab)

    def test_shape_control_receives_identical_inputs(self):
        vocab = units.grammar()
        for pair in units.PAIRS:
            rows = [units.tokens(s.replace("@", "Yendri").replace("#", "plorps")) for s in pair]
            for feature in units.encode(rows, vocab, True):
                self.assertTrue(torch.equal(feature[0], feature[1]))
            words, _ = units.encode(rows, vocab, False)
            self.assertFalse(torch.equal(words[0], words[1]))
            changed = [units.tokens(s.replace("@", "Torval").replace("#", "neebs")) for s in pair]
            self.assertTrue(torch.equal(words, units.encode(changed, vocab, False)[0]))

    def test_disagreement_invalid_offsets_and_target_rejected(self):
        for votes in ([1, 1, 2], [1, units.IMPLICIT], [units.REJECT], [-1.0], [0], [99]):
            ledger = units.UnitLedger(map(vote, votes))
            ledger.apply(*GIFT)
            self.assertEqual(ledger.apply("Torval plorps?", QUESTION).status, "unresolved")
            self.assertEqual(len(ledger.events), 1)
            self.assertFalse(ledger.unresolved)

    def test_exact_identity_plural_and_mention(self):
        for policy, expected in (("strict", None), ("regular", 12), ("mention", None)):
            readers = () if policy == "mention" else (vote(1),)
            ledger = units.UnitLedger(readers, policy=policy)
            ledger.apply(*GIFT)
            self.assertEqual(ledger.apply("Torval PLORPS?", QUESTION).value, 12)
            self.assertEqual(ledger.apply("Torval plorp?", QUESTION).value, expected)
            # A mention-only baseline will accept a distractor anywhere.
            result = ledger.apply("Torval neebs excluding plorps?", QUESTION)
            self.assertEqual(result.value, 12 if policy == "mention" else None)

    def test_refusal_blocks_followup_until_named_match(self):
        reader = vote(units.IMPLICIT)
        ledger = units.UnitLedger([reader])
        ledger.apply(*GIFT)
        self.assertEqual(ledger.apply("Torval?", QUESTION).value, 12)
        reader.predict.return_value = 1
        self.assertIsNone(ledger.apply("Torval neebs?", QUESTION).value)
        reader.predict.return_value = units.IMPLICIT
        self.assertIsNone(ledger.apply("Yendri?", QUESTION).value)
        reader.predict.return_value = 1
        self.assertEqual(ledger.apply("Torval plorps?", QUESTION).value, 12)
        reader.predict.return_value = units.IMPLICIT
        self.assertEqual(ledger.apply("Yendri?", QUESTION).value, -12)

    def test_adapter_isolated_from_base_and_reset(self):
        class Base:
            ledger = units.Ledger()

            def reply(self, raw):
                result = self.ledger.apply(raw, QUESTION)
                return None if result.value is None else (str(result.value), "basis")

        base = Base()
        candidate = units.Candidate(base, [vote(1)])
        candidate.ledger.apply(*GIFT)
        self.assertEqual(candidate.reply("Torval plorps?")[0], "12")
        self.assertEqual(candidate.reply("Torval neebs?")[0], "Which item do you mean?")
        self.assertFalse(base.ledger.events)
        candidate.reset()
        self.assertFalse(candidate.ledger.events)
        self.assertFalse(candidate.ledger.blocked)
        self.assertIsNone(candidate.ledger.previous)
        self.assertIsNone(candidate.ledger.last_reason)
        self.assertIsNone(candidate.ledger.last_unit)
        self.assertIsNone(candidate.reply("Torval plorps?"))
