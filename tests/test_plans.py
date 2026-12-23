"""ADR 0147. Independent inputs, exact binding, abstention and qualified native equivalence."""
from fractions import Fraction
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]/"experiments"


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = patch.object(sys, "path", [str(ROOT), *sys.path])
        path.start()
        cls.addClassCleanup(path.stop)
        import plan_native
        import plan_score
        cls.score, cls.native = plan_score, plan_native
        cls.chat, cls.model = plan_score.chat, plan_score.chat.model

    def test_plan_addresses_directed_and_symmetric(self):
        m = self.model
        for n, size in ((2, 9), (3, 29), (4, 68)):
            plans = m.plans(n)
            self.assertEqual(len(set(plans)), size)
            self.assertEqual(len({m.pointers(p, range(n)) for p in plans}), size)
            self.assertEqual(sum(m.labels(("mul", 0, 1, -1, -1), plans)), 2)
        self.assertEqual(m.pointers(("ratio", 0, 2, 1, 2), (1, 3, 6)), (6, 7, 2, 4))
        for n in (True, 1, 5):
            with self.assertRaises(ValueError):
                m.plans(n)

    def test_magnitudes_never_disclosed(self):
        m = self.model
        x = self.chat.parse("12 pots cost 6 coins for 2 pots")
        y = self.chat.parse("0 pots cost 61 coins for 9 pots")
        vocab = {m.NUM: 2, "pots": 3}
        self.assertEqual(m.encode(x, vocab), m.encode(y, vocab))
        ids, links, _, _ = m.encode(x, vocab)
        self.assertEqual(links[1][:4], (1, 0, 1, 0))
        self.assertNotIn(3, m.encode(x, vocab, "hidden")[0])
        self.assertEqual(m.encode(x, vocab, "unlinked")[0], ids)
        self.assertEqual(m.encode(x, vocab, "unlinked")[1][1][:6], (0,)*6)
        self.assertFalse(m.accepts(self.chat.parse("1 2 3 4 5")))
        self.assertFalse(m.accepts(self.chat.parse("word "*63+"1 2")))

    def test_no_partial_vote_or_state(self):
        m = self.model
        left, right = ("ratio", 0, 1, 2, 0), ("ratio", 0, 1, 2, 1)
        self.assertEqual(self.chat.majority([left, right], 3), m.NONE)
        self.assertEqual(self.chat.majority([left, left, right], 3), left)
        state = SimpleNamespace(problem=None)
        p = self.chat.Problems(state, SimpleNamespace(path={}))
        text = self.chat.parse("5 pots 3 coins 0 pots")
        self.assertIn("zero", p.apply_plan(left, text)[0])
        self.assertIn("zero", p.apply_plan(("div", 0, 2, -1, -1), text)[0])
        self.assertIsNone(state.problem)
        for op, i, j, expected in (("sub", 1, 0, -2), ("div", 0, 1, Fraction(5, 3)),
                                   ("add", 0, 1, 8)):
            answer, basis = p.apply_plan((op, i, j, -1, -1), text)
            self.assertEqual(self.score.g.public.extract(answer), expected)
            self.assertIn(str(expected), basis)
            self.assertIsNone(state.problem)
        with self.assertRaises(ValueError):
            p.apply_plan(("ratio", 1, 1, 2, 1), text)
        p.apply_plan(right, self.chat.parse("5 pots 3 coins 2 pots"))
        self.assertEqual((state.source, state.output, state.problem.compute()[0]),
                         ("pots", "coins", Fraction(15, 2)))

    def test_independent_groups_and_no_literal_only_winner(self):
        rows = self.score.cap.schedules()["blind"]
        keys, groups = self.score.labels(rows)
        self.assertEqual(list(map(len, groups)), [12, 4])
        for group in groups[0]:
            self.assertEqual(len({self.chat.parse(rows[i][0]).values for i in group}), 1)
        fixed = "".join(self.score.query_score.code(Fraction(1), k) for k in keys)
        report = self.score.summarize(fixed, keys, groups)
        self.assertEqual(report["single"]["all_four"], 0)
        self.assertEqual(report["longer"]["extra"], 4)

    def test_shared_vocabulary_and_matched_fit(self):
        f = self.score.fit
        record = self.score.pinned(ROOT/"results/plan_fit.json", self.score.cap.FIT)
        self.assertEqual(record["training"]["unmatched_arity"], 0)
        self.assertEqual(record["training"]["real"], 461)
        for seed in f.SEEDS:
            a, b = (record["weights"][f"{k}-{seed}"] for k in f.ARMS)
            self.assertEqual(a["initial"], b["initial"])
            self.assertNotEqual(a["sha256"], b["sha256"])
        a, b = record["data"].values()
        self.assertEqual(a["labels"], b["labels"])
        self.assertEqual(a["forced"]+b["forced"], 0)

    def test_native_retries_ties_and_failures(self):
        q = self.native.quantity_native
        if not q.BINARY.is_file() or not q.stamp().is_file() or q.stamp().read_bytes() != q.receipt():
            self.skipTest("Qualified Rust required")
        readers = tuple(self.model.Reader({"<num>": 2}).eval().requires_grad_(False) for _ in range(3))
        for reader in readers:
            reader.head.weight.zero_()
            reader.head.bias.zero_()
        panel = self.chat.Panel(readers)
        g = self.native.Guarded(panel, q.BINARY)
        text = self.chat.parse("3 4 5 6")
        self.assertEqual(g(text), self.model.NONE)
        self.assertEqual(g.report()["logits"], 204)
        self.assertEqual(g.retries, 1)
        g._call = lambda *args: self.native._Scores(status=1)
        self.assertEqual(g(text), panel(text))
        self.assertEqual(g.failures, 1)
        readers[1].far.dilation = (1,)
        with self.assertRaises(ValueError):
            self.native.Guarded(panel, q.BINARY)

    def test_training_literal_identity(self):
        from plan_lessons import lessons
        counts = {}
        for line, key in lessons():
            text = self.chat.parse(line)
            self.assertTrue(self.model.accepts(text))
            self.assertEqual(len(text.values), len(set(text.values)))
            self.assertIn(key, self.model.plans(len(text.values)))
            self.assertEqual(counts.setdefault(text.words, key), key)
        self.assertEqual(len(counts), 8256)
