"""Synthetic checks of pair encoding, listwise loss and conditional voting."""
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import binding_reader as reader
        cls.r = reader
        cls.f = reader.fit
        cls.vocab = {m: k for k, m in enumerate(reader.fit.MARKERS, 2)}

    def items(self, question, arm="full", source="Paz 13 Dola 41 Kiro 71"):
        return self.f.proposals(self.f.base.tokens(source), self.f.base.tokens(question), self.vocab, {}, arm)

    def test_local_identity_echo_without_magnitude(self):
        a = self.items("Paz plus 41?")
        b = self.items("Paz plus 71?")
        self.assertEqual(len(a), 3)
        self.assertNotEqual(a, b)
        self.assertEqual(a, self.items("Paz plus 22?", source="Paz 44 Dola 22 Kiro 52"))
        self.assertEqual(self.items("Paz plus 41?", "broken"), self.items("Paz plus 71?", "broken"))
        self.assertEqual(self.items("Paz plus 41?", "hidden"), self.items("Dola?", "hidden"))
        self.assertEqual([v[0][1:6:2] for v in a], [[2, 3, 1], [2, 1, 3], [1, 2, 3]])
        self.assertEqual(a[0][1], a[2][1])

    def test_all_ordered_labels_round_trip(self):
        from itertools import combinations
        for n in (3, 4):
            for _, program in self.r.arithmetic._programs(n):
                key = (int(program.op), program.left, program.right)
                size, pair, op = self.f.label(key, n)
                self.assertEqual(size, n)
                logits = [[0.]*8 for _ in range(3)]
                for row in logits:
                    row[op+2] = 5.
                match, reason = self.r.learned(logits, list(combinations(range(n), 2))[pair])
                self.assertEqual((match, reason), (program, "selected"))
        with self.assertRaises(ValueError):
            self.f.label((0, 0, 3), 3)

    def test_mixed_sizes_and_reproducible_gradients(self):
        rows = [self.f.tokens(x) for x in [
            ("3 milk 5 ice 9 juice", "Milk and ice?", (0, 0, 1)),
            ("3 milk 5 ice 9 juice", "Milk and juice?", (0, 0, 2)),
            ("1 rice 2 pots 8 cups 3 plums", "Pots or plums?", (1, 3, 1))]]
        data, audit = self.f.prepare(rows, self.vocab, {}, "full")
        self.assertEqual(audit["proposals"], 12)
        self.assertEqual(audit["minimum_errors"], 0)
        self.assertEqual(audit["body_errors"], 1)
        with patch.object(self.f, "EPOCHS", 1):
            model, before = self.f.fit(data, self.vocab, 11)
        from hashlib import sha256
        after = sha256(b"".join(p.detach().numpy().tobytes() for p in model.parameters())).hexdigest()
        self.assertNotEqual(after, before)
        self.assertTrue(all(p.isfinite().all() for p in model.parameters()))

    def test_mean_margin_ties_and_typed_retry(self):
        def scores(*values):
            return [[[0., x]+[0.]*6 for x in row] for row in values]
        r = self.r
        tie = scores([0]*3, [0]*3)
        self.assertEqual(r.rank(tie), (None, True))
        votes = scores([6, -1, -1], [0, 0, 0])
        self.assertEqual(r.rank(votes), (0, False))
        self.assertEqual(r.rank(votes, 1), (1, False))
        policy = r.Policy("full", None, None, infer=Mock(return_value=scores([0.0001]*3, [0]*3)),
                          reference=Mock(return_value=tie), close=[0])
        self.assertEqual(r.choose(policy, []), (None, tie))
        self.assertEqual(policy.close, [1])
        with self.assertRaises(ValueError):
            r.rank(scores([float("nan")]*3))

    def test_fixed_pair_removes_other_programs_but_keeps_missing(self):
        r = self.r
        panel = Mock()
        sample = r.wide.prepare("3 cups 6 mugs 9 plates. How many?")
        missing = r.arithmetic.roles.MISSING
        logits = r.torch.zeros(3, missing+1)
        panel._scores.return_value = logits
        self.assertEqual(r.conditional(panel, sample, (1, 2)), (None, "operation tie"))
        logits[:, missing] = 1
        logits[:, 1] = 100
        self.assertEqual(r.conditional(panel, sample, (1, 2)), (None, "missing"))
        logits[:, 12] = 10
        self.assertEqual(r.conditional(panel, sample, (1, 2))[0], r.Program.decode((0, 1, 2)))
        logits[:, 112] = 200  # Negative difference is never a legal selection.
        self.assertEqual(r.conditional(panel, sample, (1, 2))[0], r.Program.decode((0, 1, 2)))
