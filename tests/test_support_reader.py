from importlib.util import find_spec
import unittest


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class CommonSupport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from experiments.owner_replay import support
        cls.s = support

    def setUp(self):
        def fact(owner, item, n):
            return self.s.Statement(str(n), frozenset((owner, item, "trunk")), "now", n)
        self.rows = [fact("ori", "cords", 0), fact("lee", "cords", 6), fact("lee", "clips", 2)]

    def question(self, who, what, attr="now"):
        return self.s.Statement("?", frozenset((who, what, "trunk")), attr, None)

    def test_distributed_evidence_cannot_answer(self):
        query = self.question("ori", "clips")
        self.assertEqual(self.s.discriminators(self.rows, query), {"ori", "clips"})
        self.assertEqual(self.s.decide(self.rows, query).kind, "missing")
        self.assertIsNone(self.s.decide(self.rows, self.question("unknown", "cords")))

    def test_preserve_zeros_alternate_property_and_conflicts(self):
        q = self.question("ori", "cords")
        zero = self.s.render(q, self.s.decide(self.rows, q))
        self.assertEqual((zero.action, zero.sources), (0, ("0",)))
        alt = self.s.decide(self.rows, self.question("ori", "cords", "limit"))
        self.assertEqual((alt.kind, alt.rows), ("missing", (self.rows[0],)))
        disputed = self.s.Statement("Conflicting", q.terms, "now", 42)
        for rows in ([*self.rows, disputed], [disputed, *self.rows]):
            result = self.s.render(q, self.s.decide(rows, q))
            self.assertEqual(result.action, "conflict")
            self.assertEqual(set(result.sources), {"0", "Conflicting"})

    def test_unparsed_amount_vetoes_only_the_matching_combination(self):
        q = self.question("ori", "cords")
        unread = self.s.Statement("?", q.terms, None, None)
        self.assertIsNone(self.s.decide(self.rows+[unread], q))
        other = self.question("lee", "cords")
        self.assertEqual(self.s.decide(self.rows+[unread], other).kind, "number")

    def test_ambiguous_single_line_never_binds_one_number(self):
        from types import SimpleNamespace
        classifier = SimpleNamespace(freq={}, classify=lambda text: "limit")
        reader = self.s.Reader(classifier)
        row, ask = reader.read("15 cords or 30 clips for Ori.")
        self.assertIsNone(row.count)
        self.assertFalse(ask)
