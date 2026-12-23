"""Candidate and training checks. Invented prompts only. No data archives or local DLL."""
from importlib.util import find_spec
from random import Random
from pathlib import Path
import unittest


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class InventoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from experiments.owner_replay import inventory, scope_fit
        cls.inv, cls.fit = inventory, scope_fit

    def test_supervision_resolves_actual_positions(self):
        pattern = "{n} {items} are in {person}'s {place}."
        tokens, pos = self.fit.render(1, pattern, Random(42))
        self.assertEqual(pos, [5, 8, 2, 1])
        self.assertEqual(tokens[pos[2]-1][-1], "s")
        self.assertEqual(self.fit.render(4, pattern, Random(42))[1], [0]*4)
        with self.assertRaises(ValueError):
            self.fit.render(0, "Missing {place}.", Random(42))

    def test_amounts_cannot_enter_the_reader_input(self):
        learn = self.fit.learn
        for arm in learn.ARMS:
            self.assertEqual(learn.encode(learn.tokenize("Sa's bowl has 12 seeds."), {}, arm),
                             learn.encode(learn.tokenize("Sa's bowl has 6 seeds."), {}, arm))

    def test_zero_missing_and_wrong_owner_or_object(self):
        row = self.inv.Reading
        q = row("Tavi?", "now", "tavi", "tubes", "cart", None)
        other = row("Maximum 8.", "limit", "tavi", "tubes", "cart", 8)
        present = row("Empty.", "now", "tavi", "tubes", "cart", 0)
        unrelated = [row("Ab.", "now", "tavi", "tubs", "cart", 9),
                     row("Cd.", "now", "mori", "tubes", "cart", 2)]
        self.assertIsNone(self.inv.answer(unrelated, q))
        missing = self.inv.answer([other, *unrelated], q)
        self.assertEqual((missing.action, missing.attribute), ("missing", "now"))
        for rows in ([other, present, *unrelated], [*unrelated, present, other]):
            answer = self.inv.answer(rows, q)
            self.assertEqual((answer.action, answer.sources), (0, (present.line,)))
        extra = row("Wrong.", "now", "tavi", "tubes", "cart", 4)
        self.assertIsNone(self.inv.answer([present, extra], q))

    def test_only_the_learned_label_selects_a_property(self):
        class Fixed:
            def classify(self, line):
                return self.label
            def select(self, lines, question):
                return 0 if len(lines) == 1 else None
        model = Fixed()
        c = self.inv.Candidate(sparse=model)
        model.label = "limit"
        self.assertIsNone(c.reply("This has 23."))
        self.assertIsNone(self.inv.interpret("Try 12.75.", None, model))
        self.assertIsNone(self.inv.interpret("Try -4.", None, model))
        model.label = "ask_now"
        self.assertIn("don't know", c.reply("Which value?")[0])
        model.label = "ask_limit"
        self.assertIn("23", c.reply("Which value?")[0])
        self.assertIn("This has 23.", c.last.basis)
        c.reset()
        self.assertIsNone(c.reply("Which value?"))
        for _ in range(12):
            c.reply("Walk away.")
        self.assertEqual(len(c.lines), 7)

    def test_all_trained_models_remain_external(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            with self.assertRaises(FileExistsError):
                self.fit.fit(Path(folder), Path(folder) / "manifest.json")
            self.assertFalse(list(Path(folder).iterdir()))
