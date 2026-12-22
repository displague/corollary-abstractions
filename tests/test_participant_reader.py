"""ADR 0078. Independent tests use no sealed conversations or checkpoints."""
from dataclasses import replace
from importlib.util import find_spec
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
from owned import Participants, request
import participant_checks as checks

CASE = dict(owner="Hana", a="Neil", b="Anne", name="blork", unit="pins", amount=21,
            measurement="Hana's blork holds up to 21 pins.",
            sender_verb="said", listener_verb="heard",
            source_first="It was said by {a} and heard by {b}.",
            source_second="It was heard by {a} and said by {b}.")


class Reversals(unittest.TestCase):
    def test_pair_keeps_names_fixed_and_requires_a_change_of_direction(self):
        for after in (False, True):
            pairs = list(checks.reversals(CASE, after))
            self.assertEqual(len(pairs), 2)
            for left, right in pairs:
                roles = checks.target(request(left.text), left, right.speaker)
                reverse = checks.target(request(right.text), right, left.speaker)
                self.assertEqual(roles, replace(reverse, listener=reverse.speaker, speaker=reverse.listener))
                self.assertNotEqual(roles.speaker, roles.listener)
                tied = checks.baselines((left, right), [1], {}, (0,))
                self.assertEqual(tied["lexical_correct"], 1)
                self.assertEqual(tied["fixed_correct"], 1)
                for w, n in ((1, 2), (-1, 0)):
                    control = checks.baselines((left, right), [w], {"said": (1,)}, (0,))
                    self.assertEqual(control["lexical_correct"], n)

    def test_changed_bag_or_direction_is_rejected(self):
        for change in (dict(sender_verb="heard"),
                       dict(source_second="It was heard by {a} but said by {b}.")):
            with self.assertRaises(ValueError):
                list(checks.reversals(dict(CASE, **change), False))


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional training dependencies")
class ParticipantsTest(unittest.TestCase):
    def test_balanced_positions_and_control_labels(self):
        import train_participants as t
        data, vocab = t.examples(30)
        self.assertEqual((data, vocab), t.examples(30))
        x, y, audit = t.arrays(data, vocab, {})
        self.assertEqual(audit["positives"], 120)
        self.assertEqual(audit["conflicts"], 0)
        self.assertEqual(x.shape, (240, 40, 17))
        self.assertFalse(x[:, :, 2:].any())
        self.assertTrue((y.reshape(30, 8, 6)[:, 4:] == -1).all())
        self.assertEqual(checks.lexical_weights(data, {}, (0,)), [0])
        for i in range(0, len(data), 8):
            for j in (i, i+2):
                (turn, a), (other, b) = data[j:j+2]
                self.assertEqual(a[:4], b[:4])
                self.assertEqual(a[4:], b[4:][::-1])
                self.assertEqual(turn.quantities[0][0], a[2])
                self.assertEqual(turn.tokens[a[-1]], other.tokens[b[-2]])

    def test_external_information_can_separate_an_unknown_pair(self):
        from participant_reader import MISSING, encode
        pair = next(checks.reversals(CASE, True))
        turns = [request(c.text) for c in pair]

        def same(table):
            return encode(turns[0], {}, table) == encode(turns[1], {}, table)

        self.assertTrue(same({}))
        self.assertFalse(same({"said": (1,)+MISSING[1:]}))

    def test_majority_must_agree_on_all_six_addresses_and_types(self):
        from participant_reader import Panel
        vote = Participants(1, 2, 3, 0, 4, 5)

        def classify(*values):
            return Panel([SimpleNamespace(classify=lambda t, v=v: v) for v in values]).classify(None)

        self.assertEqual(classify(vote, vote, None), vote)
        self.assertIsNone(classify(vote, replace(vote, listener=6), None))
        self.assertIsNone(classify(vote, replace(vote, owner=False), None))
        self.assertIsNone(classify(vote, [], vote))

    def test_incompatible_weights_and_nonfinite_scores_cannot_issue_a_proposal(self):
        import torch
        import participant_reader as r
        model = r.Reader({}, {}).eval()
        turn = request(CASE["measurement"])
        with patch.object(model, "forward", return_value=(
                torch.ones(1), torch.full((1, 40, 6), float("nan")))):
            self.assertIsNone(model.classify(turn))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = r.path(root, "closed", 11)
            path.parent.mkdir()
            data = dict(state=model.state_dict(), meta=r.metadata("closed", 11, "a"), vocab={})
            torch.save(data, path)
            self.assertFalse(r.load(root, "closed", 11, {}, "a").training)
            with self.assertRaises(ValueError):
                r.load(root, "closed", 11, {}, "b")
            with torch.no_grad():
                model.gate.bias.fill_(float("inf"))
            torch.save(data, path)
            with self.assertRaises(ValueError):
                r.load(root, "closed", 11, {}, "a")
