import unittest

from experiments.owner_replay import repair_chat as replay, support


class SourceTests(unittest.TestCase):
    def test_occurrence_not_the_quoted_text_determines_sources(self):
        a = support.Statement("A holds 4.", frozenset({"a", "holds"}), "limit", 4)
        b = replay.Projection(a.text, a.terms, a.kind, 8, ("I meant 8.",))
        for chosen in (a, b):
            verdict = support.Verdict("number", (chosen,))
            answer = replay.Revision.render(a, verdict)
            self.assertEqual(answer.action, chosen.count)
            self.assertEqual(answer.sources, (a.text,) if chosen is a else (a.text, *b.amendments))

    def test_chain_uses_both_edits_and_reset_forgets_them(self):
        first = ("Jo has 4.", "Mei has 3.", "Make that 6.", "Try 2.", "Mei?")
        terms = frozenset({"Mei", "has"})
        inputs = {
            s: (support.Statement(s, terms if i else frozenset({"Jo", "has"}), "now", n), n is None)
            for i, (s, n) in enumerate(zip(first, (4, 3, 6, 2, None), strict=True))
        }

        class Reader:
            read = staticmethod(inputs.__getitem__)

        def run(guard):
            c = replay.Revision(Reader(), lambda t: t in first[2:4], lambda t: t in first[:2],
                                require_both=guard)
            for line in first:
                c.reply(line)
            return c

        case = run(False)
        self.assertEqual(case.last.sources, first[1:4])
        self.assertEqual(case.last.action, 2)
        self.assertEqual(case.changes, 2)
        case.reset()
        self.assertEqual((case.changes, case.last, case.lines), (0, None, ()))
        self.assertEqual(run(True).changes, 0)

    def test_each_mode_names_only_its_own_repair_weights(self):
        for name in ("reference", "frozen", "state", "chat", "public", "transferred", "verify"):
            d = replay.provenance(name)
            self.assertEqual(d.get("ledger"), replay.trial.LEDGER
                             if name in ("chat", "public", "transferred", "verify") else None)
            self.assertEqual(d.get("augmented_ledger"), replay.PIN
                             if name in ("state", "chat", "public", "verify") else None)
            self.assertEqual("inputs" in d, name not in ("public", "verify"))
