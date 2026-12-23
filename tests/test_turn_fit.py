"""Check the turn curriculum and matching controls without archives or model fits."""
from collections import Counter
from importlib.util import find_spec
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from experiments import turn_lessons
from experiments.operation_program import Python


ROOT = Path(__file__).resolve().parents[1]/"experiments"


class ContrastTests(unittest.TestCase):
    def test_program_pairs_have_identical_facts_and_distinct_answers(self):
        pairs = list(turn_lessons.pairs())
        self.assertEqual(len(pairs), 1600)
        self.assertEqual(pairs[:20], list(turn_lessons.pairs(size=20)))
        with self.assertRaises(ValueError):
            list(turn_lessons.pairs(size=19))
        counts = Counter()
        for (source, request, left), (same, alternate, right) in pairs:
            self.assertEqual(source, same)
            self.assertNotEqual(request, alternate)
            self.assertEqual(request[-1] in "?.", alternate[-1] in "?.")
            self.assertFalse(any(c.isdigit() for c in request+alternate))
            x, y = (int(word.rstrip(".")) for word in source.split() if word.rstrip(".").isdigit())
            self.assertNotEqual(x, y)
            answers = []
            for label in (left, right):
                if label == 6:
                    continue
                op = (0, 1, 1, 2, 3, 3)[label]
                args = (y, x) if label in (2, 5) else (x, y)
                value = Python.calculate(op, *args)
                self.assertGreater(value, 0)
                answers.append(value)
            self.assertEqual(len(set(answers)), 1 if 6 in (left, right) else 2)
            counts[left, right] += 1
        self.assertEqual(counts, {(0, 1): 160, (0, 2): 160, (0, 4): 160, (0, 5): 160,
                                  (1, 4): 160, (2, 5): 160, (3, 0): 320, (0, 6): 320})


@unittest.skipUnless(find_spec("torch"), "requires Torch")
class TurnFitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(sys, "path", [str(ROOT), *sys.path]):
            import turn_fit
        cls.fit = turn_fit

    def test_local_names_and_inflected_links_are_scoped_to_the_example(self):
        source = ("Niva", "took", "7", "and", "Pardu", "took", "12")
        query = ("Niva", "take", "NIVA", "Tali", "7")
        forms = {"took": frozenset({"take"}), "take": frozenset({"take"})}
        vocab = {"and": 2, "took": 3, "take": 4}
        ids, flags = self.fit.encode(source, query, vocab, forms, "full")
        self.assertEqual(ids, [5, 3, 1, 2, 6, 3, 1, 5, 4, 5, 7, 1])
        self.assertEqual([i for i, row in enumerate(flags) if row[-1]], [0, 1, 2, 5, 7, 8, 9, 11])
        self.assertEqual(self.fit.encode(("Zira",)+source[1:], ("Zira", "take", "ZIRA", "Tali", "7"),
                                         vocab, forms, "full"), (ids, flags))
        broken, cleared = self.fit.encode(source, query, vocab, forms, "broken")
        self.assertEqual(broken, ids[:7]+[7, 4, 7, 8, 1])
        self.assertFalse(any(row[-1] for row in cleared))
        self.assertEqual([row[:-1] for row in flags], [row[:-1] for row in cleared])
        self.assertEqual(self.fit.encode(source, ("Guri", "take", "GURI", "Tali", "7"),
                                         vocab, forms, "broken"), (broken, cleared))

    def test_hidden_has_no_question_length_case_lexical_or_echo_signal(self):
        source = ("Mika", "found", "3", "stones", "and", "9", "shells")
        requests = [("MIKA", "3", "stones", "?"), ("Zoe",), ("found", "9", "and", "9", "shells")]
        cases = [(source, query, i) for i, query in enumerate(requests)]
        vocab = {"and": 2, "found": 3}
        (ids, flags, labels), hidden = self.fit.prepare(cases, vocab, {}, "hidden")
        self.assertEqual(ids.shape[1], len(source)+1)
        self.assertEqual(labels.tolist(), [0, 1, 2])
        self.assertTrue(ids.eq(ids[0]).all())
        self.assertTrue(flags.eq(flags[0]).all())
        self.assertFalse(flags[:, :, -1].any())
        self.assertEqual((hidden["unique"], hidden["conflicting"], hidden["minimum_errors"]), (1, 1, 2))
        _, full = self.fit.prepare(cases, vocab, {}, "full")
        self.assertEqual((full["unique"], full["conflicting"], full["minimum_errors"]), (3, 0, 0))

    def test_vocabulary_excludes_numbers_and_bounds_address_space(self):
        fit = self.fit
        vocab = fit.inventory([(("Keep", "9"), ("7",), 0)]*4+[(("rare",), ("9",), 0)],
                              [(("Repeat",), ("1",), 0)]*15)
        self.assertEqual(vocab, {"keep": 2, "repeat": 3})
        names = tuple("name"+chr(97+i//26)+chr(97+i%26) for i in range(fit.base.WIDTH))
        ids, _ = fit.encode(names[:-1], names[-1:], vocab, {}, "full")
        self.assertEqual(set(ids), set(fit.table(vocab).values())-set(vocab.values()))
        for a, b, arm in ((names, ("extra",), "hidden"), ((), names, "full"),
                          (names, (), "full"), (("a",), ("b",), "other")):
            with self.assertRaises(ValueError):
                fit.encode(a, b, vocab, {}, arm)

    def test_repeat_control_preserves_ordered_labels_while_removing_alternate(self):
        fit = self.fit
        pairs = list(turn_lessons.pairs(20))
        original = [r for pair in pairs for r in pair]
        repeated = list(fit.repeated(pairs))
        self.assertEqual([r[-1] for r in original], [r[-1] for r in repeated])
        self.assertEqual(Counter(r[0] for r in original), Counter(r[0] for r in repeated))
        self.assertEqual(len(set(repeated)), len(set(original))//2)
        for bad in ([pairs[0]], [pairs[0], pairs[2]]):
            with self.assertRaises(ValueError):
                list(fit.repeated(bad))

    def test_mock_training_sources_match_labels_in_every_condition(self):
        fit = self.fit
        real = [("Tom saved 12 shells and 4 bells", "How many things?", (0, 0, 1)),
                ("You had 8 pens and 2 jars", "Pens per jar?", (3, 0, 1)),
                ("Zöe saved 3 pins and 5 keys", "How many things?", (0, 0, 1))]
        pairs = list(turn_lessons.pairs(20))
        scene = "I have 9 cups and 3 hats"
        common = [(scene, "How many?", 1, 0), (scene, "How many shoes?", 0, -100)]*1440
        with patch.object(fit.turn_sources, "dataset", return_value=(real, {})), \
                patch.object(fit.turn_lessons, "pairs", return_value=pairs), \
                patch.object(fit.base, "lessons", return_value=common):
            _, datasets, audit = fit.materials()
        self.assertEqual(audit["source"]["tokenized"], 2)
        self.assertEqual(audit["authentic_draws"], 8)
        full = datasets["full"]
        self.assertEqual(audit["other"], 1440+480)
        self.assertEqual(len(full), 40+1440+480+8)
        self.assertEqual(Counter(row[-1] for row in full[40:-8]), {0: 1440, fit.MISSING: 480})
        self.assertEqual([label for _, _, label in full[-8:]], [0, 4]*4)
        for arm in fit.ARMS:
            rows = datasets[arm]
            self.assertEqual([r[-1] for r in rows], [r[-1] for r in full])
            if arm != "generated":
                self.assertEqual(rows[-8:], full[-8:])
        self.assertTrue(set(datasets["generated"][-8:]) <= set(full[:-8]))
        self.assertTrue(set(datasets["generated"]).isdisjoint(full[-8:]))
        self.assertEqual(set(r[-1] for r in full), set(range(7)))
