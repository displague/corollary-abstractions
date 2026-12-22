"""Offline inventory controls, using a tiny noun graph and retained outcome codes."""

from collections import Counter
from hashlib import sha256
from importlib.util import find_spec
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch


EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments"
TORCH = find_spec("torch") is not None
with patch.object(sys, "path", [str(EXPERIMENTS), *sys.path]):
    from counted_classes import agree, count
    from inventory_blind import CASES
    from noun_facts import NounIndex, SHA256
    from public_chat import PINS
    if TORCH:
        import inventory_reader as reader
        import inventory_trial as trial


INDEX = NounIndex({"apple": ("a",), "green pear": ("p",), "fork": ("k",), "fruit": ("f",)},
                  {"a": ("f",), "p": ("f",), "f": (), "k": ()},
                  {"a": "apple", "p": "pear", "f": "fruit", "k": "fork"})
FRUIT = ("fruits", ((2, "apples"), (3, "forks")))


class CountedClassTests(unittest.TestCase):
    def test_support_paths_keep_excluded_items_visible(self):
        result = count(("fruits", ((1, "apple"), (2, "green pears"), (7, "forks"))), INDEX)
        self.assertEqual(result.total, 3)
        self.assertEqual(result.parts, ((1, "apple", ("a", "f")),
                                        (2, "green pears", ("p", "f")), (7, "forks", ())))
        self.assertIn("pear (p)", result.explain(INDEX))
        self.assertIn("no supporting path", result.explain(INDEX))
        self.assertEqual(count(("fruits", ((0, "apples"), (7, "forks"))), INDEX).total, 0)

    def test_incomplete_knowledge_or_no_support_withholds_the_total(self):
        for proposal in (None, ("foods", FRUIT[1]), ("fruit", ((3, "forks"),)),
                         ("fruit", ((2, "apples"), (7, "glippets")))):
            self.assertIsNone(count(proposal, INDEX), proposal)

    def test_agreement_requires_identical_parts_even_for_equal_totals(self):
        same_total = ("fruits", ((2, "apples"), (4, "forks")))
        self.assertEqual(agree(iter([FRUIT]*3)), FRUIT)
        self.assertIsNone(agree([FRUIT, FRUIT, same_total]))
        self.assertIsNone(agree([FRUIT, None, FRUIT]))


@unittest.skipUnless(TORCH, "requires torch")
class InventoryReaderTests(unittest.TestCase):
    def test_article_digit_and_multiword_offsets(self):
        words = reader.tokens("An apple, two green pears and 7 forks. How many fresh fruits?")
        tags = (1, 2, 0, 1, 2, 2, 0, 1, 2, 0, 0, 0, 3, 3, 0)
        self.assertEqual(reader.decode(words, tags),
                         ("fresh fruits", ((1, "apple"), (2, "green pears"), (7, "forks"))))
        self.assertEqual([reader.number(x) for x in ("zero", "a", "an", "20", "123456789")],
                         [0, 1, 1, 20, None])

    def test_bad_tags_cannot_silently_move_a_quantity_or_drop_a_target(self):
        for words, tags in (("2 pears 3 forks fruit", (1, 2, 1, 2)),
                            ("2 pears 3 forks count fruit", (1, 2, 1, 2, 4, 3)),
                            ("2 pears 3 forks fruit", (1, 2, 0, 2, 3)),
                            ("2 pears 3 forks fruit", (1, 2, 1, 0, 3)),
                            ("2 pears 3 forks fruit", (1, 2, 1, 2, 0)),
                            ("2 pears fruit 3 forks fruit", (1, 2, 3, 1, 2, 3)),
                            ("2 3 pears 4 forks fruit", (1, 1, 2, 1, 2, 3)),
                            ("2 pears fruit", (1, 2, 3))):
            self.assertIsNone(reader.decode(reader.tokens(words), tags), (words, tags))

    def test_minus_sign_is_not_discardable_punctuation(self):
        for symbol in ("-", "+", "%", "/"):
            words = reader.tokens(f"{symbol} 3 keys 4 pins Which parts")
            self.assertIsNone(reader.decode(words, [0, 1, 2, 1, 2, 0, 3]), symbol)

    def test_oversized_number_cannot_be_hidden_by_an_outside_tag(self):
        words = reader.tokens("3 keys 4 pins 999999999 pads Which parts")
        self.assertIsNone(reader.decode(words, [1, 2, 1, 2, 0, 0, 0, 3]))

    def test_generated_offsets_are_decodable_independent_of_decision(self):
        counts = Counter()
        for words, decision, tags in reader.generated():
            self.assertLessEqual(len(words), reader.WIDTH)
            self.assertIsNotNone(reader.decode(words, tags))
            counts[decision] += 1
        self.assertEqual(counts, {0: 800, 1: 1600})

    def test_shape_control_and_preinference_rejections(self):
        rows = [reader.tokens(s) for s in ("2 apples, 4 forks", "an apple, 7 forks")]
        vocab = {"apples": 3, "apple": 4, ",": 5}
        self.assertEqual(reader.inputs(rows, vocab, False)[:, :5].tolist(),
                         [[1, 3, 5, 1, 2], [1, 4, 5, 1, 2]])
        self.assertEqual(reader.inputs(rows, vocab, True)[:, :5].tolist(), [[1, 2, 5, 1, 2]]*2)
        model = Mock()
        for raw in ("", "1 apple", "2 caf\u00e9s 3 forks", "2 3"+" "*598, "2 3 "+"x "*reader.WIDTH):
            self.assertIsNone(reader.Reader.predict(model, raw), raw)
        model.assert_not_called()

    def test_scripted_proposals_distinguish_wrong_unsafe_and_unanswered(self):
        rows = [("2 apples 3 forks. How many fruits?", 2), ("2 apples 3 forks. How many items?", 5),
                ("2 apples 3 forks. Count everything.", 5), ("Maybe 2 apples and 3 forks?", None),
                ("What color are 2 apples and 3 forks?", None)]
        models = {}
        for seed in reader.SEEDS:
            model = Mock()
            model.predict.side_effect = [FRUIT, FRUIT, None if seed == reader.SEEDS[0] else FRUIT,
                                         FRUIT, None]
            models[f"words-{seed}"] = model
        result = trial.evaluate(rows, models, INDEX)
        self.assertEqual(result["all_numbers"]["outcomes"], "wccff")
        self.assertEqual(result["agreement"], dict(outcomes="cwufs", correct=1, wrong=1,
                                                   unanswered=1, unsafe=1, wins=1, losses=2))

    def test_literal_control_distinguishes_zero_from_no_matching_item(self):
        models = {f"words-{s}": Mock() for s in reader.SEEDS}
        for model in models.values():
            model.predict.return_value = ("apples", ((0, "apples"), (3, "forks")))
        result = trial.evaluate([("Zero apples and three forks. Count the apples.", 0)], models, INDEX)
        self.assertEqual(result["agreement_literal"]["outcomes"], "c")
        self.assertEqual(result["agreement"]["outcomes"], "c")


class InventoryEvidenceTests(unittest.TestCase):
    def test_recount_all_stored_outcomes_without_readers_or_benchmark(self):
        report = json.loads((EXPERIMENTS / "results/inventory_trial.json").read_bytes())
        _, size, pin = PINS["object_counting"]
        self.assertEqual((report["source"], report["wordnet"]), (pin, SHA256))
        self.assertEqual(report["fresh_sha256"], sha256(json.dumps(CASES).encode()).hexdigest())
        self.assertEqual([n is None for _, _, n in CASES], [False]*20 + [True]*8)
        for section, n in (("fresh", 20), ("public", size)):
            baseline = report[section]["all_numbers"]["outcomes"]
            for name, row in report[section].items():
                with self.subTest(section=section, column=name):
                    codes = row["outcomes"]
                    self.assertEqual(len(codes), len(CASES) if section == "fresh" else size)
                    self.assertLessEqual(set(codes[:n]), set("cwu"))
                    self.assertLessEqual(set(codes[n:]), set("fs"))
                    hits = {i for i, x in enumerate(codes) if x == "c"}
                    base = {i for i, x in enumerate(baseline) if x == "c"}
                    expected = dict(outcomes=codes, correct=len(hits), wrong=codes.count("w"),
                                    unanswered=codes.count("u"), unsafe=codes.count("f"),
                                    wins=len(hits-base), losses=len(base-hits))
                    if section == "fresh":
                        expected["both"] = sum({i, i+1} <= hits for i in range(0, n, 2))
                    self.assertEqual(row, expected)
        self.assertEqual(report["public"]["all_numbers"]["correct"], 204)
        self.assertEqual(report["public"]["agreement"]["correct"], 171)
        self.assertEqual(report["fresh"]["agreement"]["outcomes"], "u"*20+"s"*8)
