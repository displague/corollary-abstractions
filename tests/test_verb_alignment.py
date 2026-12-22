"""ADR 0079. Check alignment and the paired control without real evaluation data."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))


class ProjectionTests(unittest.TestCase):
    def test_joint_majority_is_stricter_than_two_independent_votes(self):
        from participant_projection import agrees, ROLES

        correct = dict(speaker=2, listener=6, name=8)
        raw = dict(blocked=False, target=correct,
                   proposals=[correct, dict(correct, speaker=4), dict(correct, listener=5)])
        for role in ROLES:
            self.assertTrue(agrees(raw, (role,)))
        self.assertFalse(agrees(raw, ROLES))
        raw["proposals"] = [correct, dict(correct, name=4), None]
        self.assertTrue(agrees(raw, ROLES))
        self.assertFalse(agrees(raw, ("name",)))
        self.assertFalse(agrees(dict(blocked=True), ROLES))

    def test_missing_direction_cannot_pass(self):
        from participant_projection import summarize

        incomplete = dict(rows=[dict(raw=dict(blocked=True))], complete=False)
        with self.assertRaises(ValueError):
            summarize([dict(reader=dict(records=[[incomplete]]))], "reader")


@unittest.skipUnless(find_spec("torch") and find_spec("numpy"), "optional training dependencies")
class AlignmentTests(unittest.TestCase):
    def test_gate_is_counted_even_if_address_validation_would_abstain(self):
        from collections import Counter
        from types import SimpleNamespace
        from alignment_trial import gate

        bad = SimpleNamespace(predict=lambda t: (2,)*8)
        panel = SimpleNamespace(models=[bad, SimpleNamespace(predict=lambda t: None), bad])
        counts = Counter()
        self.assertEqual(gate(counts, panel, None), [(2,)*8, None, (2,)*8])
        self.assertEqual(dict(counts), {"11_active": 1, "23_active": 0, "47_active": 1, "active": 1})

    def test_only_the_learned_verb_addresses_can_orient_the_names(self):
        from owned import Participants, request
        from verb_alignment import Aligned, base

        t = request("Ivy sent this and Jo heard it. Nell's barlo holds 8 rods.")
        flags = (1,)+base.MISSING[1:]
        # Test the link independently of learned weights.
        net = Aligned({}, {"sent": flags, "barlo": flags}, flags)
        first = Participants(11, 14, 13, 8, 0, 4)
        second = Participants(11, 14, 13, 8, 4, 0)
        for (a, b), expect in (((1, 5), first), ((5, 1), second), ((1, 1), None),
                               ((3, 5), None), ((1, 17), None), ((1, -1), None)):
            with patch.object(net, "predict", return_value=(11, 14, 13, 8, 0, 4, a, b)):
                self.assertEqual(net.classify(t), expect)

    def test_alignment_examples_differ_only_in_labels(self):
        import numpy as np
        import train_alignment as training

        data, vocab, weights = training.examples({"heard": (1,)+(0,)*14}, n=64)
        self.assertLess(weights[0], 0)
        direct, aligned = [list(training.labels(data, arm)) for arm in ("direct", "aligned")]
        x, y, _ = training.previous.arrays(direct, vocab, {})
        other, roles, _ = training.previous.arrays(aligned, vocab, {})
        np.testing.assert_array_equal(x, other)
        np.testing.assert_array_equal(y[:, :4], roles[:, :4])
        for i in range(0, len(data), 8):
            for start in (i, i+3):
                self.assertTrue((roles[start+2] == -1).all())
                np.testing.assert_array_equal(roles[start], roles[start+1])
                a, b, x1, x2 = roles[start, 4:]
                self.assertLess(a, b)
                self.assertLess(x1, x2)
                self.assertEqual(list(y[start, 4:]), [a, b])
                self.assertEqual(list(y[start+1, 4:]), [b, a])
                tokens = direct[start][0].tokens
                reverse = direct[start+1][0].tokens
                self.assertEqual([x1, x2], [p for p, v in enumerate(tokens) if v != reverse[p]])
                for p in (x1, x2):
                    self.assertNotIn(tokens[p], vocab)
            self.assertTrue((roles[i+6:i+8] == -1).all())

    def test_gate_controls_share_the_positive_surface_shortcut(self):
        import train_alignment as training

        data, _, _ = training.examples({}, n=50)
        for j in range(0, len(data), 8):
            for row in data[j:j+3]:
                self.assertGreaterEqual(row[0].tokens.count("by"), 2)
            self.assertNotEqual(data[j][1], data[j+2][1])
