"""Supplied-span diagnostics without a native build, checkpoints or WordNet."""
import json
import unittest

from experiments.owner_replay import span_heads as heads


class Index:
    def known(self, word):
        return word in {"birds", "trees", "red", "red hens", "hens", "pines", "spruce"}

    def path(self, word, target):
        return (word, target) if (word, target) in {
            ("red", "birds"), ("hens", "birds"), ("pines", "trees"),
            ("spruce", "trees"), ("spruce", "birds")} else ()


def rows(first="red hens", second="pines", targets=("birds", "trees")):
    return heads.mentions([dict(id=1, items=[(2, first, 0), (1, second, 1)], targets=targets)], {})


class SpanHeads(unittest.TestCase):
    def test_positions_are_supplied_by_occurrence(self):
        phrase = "bar of lemon soap"
        a, b = rows(phrase, phrase)
        self.assertEqual((a.head, b.head), (5, 5))
        self.assertEqual(a.tokens, ("2", "bar", "of", "lemon", "soap"))
        with self.assertRaises(ValueError):
            rows("red 2 hens")
        with self.assertRaises(ValueError):
            rows("red-hens")

    def test_masked_counts_and_conflicting_heads(self):
        keys = [dict(id=1, items=[(2, "red hens", 0), (7, "blue pens", 1)], targets=["birds", "pens"])]
        conflict = heads.mentions(keys, {(1, 0): 2})
        same = heads.mentions(keys, {})
        self.assertEqual(heads.encoding_stats(conflict, {}), dict(
            distinct=1, singleton=0, repeated_same_head=0, conflicting_heads=1))
        self.assertEqual(heads.encoding_stats(same, {})["repeated_same_head"], 1)

    def test_wrong_head_can_match_both_questions(self):
        result = heads.grade(rows(), [2, 2], Index())
        self.assertEqual(result["head"]["wrong"], 1)
        self.assertEqual(result["lookup"]["questions"]["pairs"], 1)
        self.assertEqual(result["lookup"]["with_heads"]["supported"], 0)
        self.assertEqual(result["lookup"]["intended_with_head"], 1)
        self.assertEqual(heads.grade(rows(), [3, 2], Index())["lookup"]["with_heads"]["pairs"], 1)

    def test_unknown_target_and_incorrect_inclusions(self):
        terms = ["hens", "pines"]
        r = heads.lookup(rows(targets=("small birds", "trees")), terms, Index())
        self.assertEqual((r["questions"]["codes"], r["exact"]), (".+", 0))
        r = heads.lookup(rows(second="spruce"), ["hens", "spruce"], Index())
        self.assertEqual((r["questions"]["codes"], r["intended"], r["other"], r["exact"]), (".+", 2, 1, 1))
        r = heads.lookup(rows(), ["hens", "unknown"], Index())
        self.assertEqual(r["questions"]["supported"], 0)

    def test_prefix_end_and_whole_prefix_can_differ(self):
        with heads.plain.offline():
            r = heads.controls(rows(), Index())
        end = r["methods"]["prefix_end"]
        self.assertEqual(end["addresses"], [3, 2])
        self.assertEqual(end["lookup"]["intended"], 2)
        self.assertEqual(r["prefix"]["intended"], 1)
        for p in (0, None, 1):
            result = heads.grade(rows(), [p, 2], Index())
            self.assertEqual(result["head"]["abstained"], int(p != 1))
            self.assertEqual(result["lookup"]["missing"], 1)
            self.assertEqual(result["lookup"]["questions"]["supported"], 0)

    def test_retained_addresses_cover_each_mention_once(self):
        saved = json.loads((heads.learn.ROOT/"results/span_heads.json").read_bytes())
        self.assertEqual(saved["pins"], heads.panels.PINS)
        with heads.plain.offline():
            writers = heads.writers()
        for name, (inputs, key, mentions) in writers.items():
            group = saved["groups"][name]
            self.assertEqual((group["inputs"], group["key"], group["items"]), (inputs, key, len(mentions)))
            self.assertEqual(len(mentions), 81 if name == "opened" else 63)
            m = group["methods"]
            labels = [r.head for r in mentions]
            self.assertEqual(m["labeled"]["addresses"], labels)
            self.assertEqual(m["last"]["addresses"], [len(r.tokens) for r in mentions])
            exceptions = [r.tokens[r.head-1] for r in mentions if r.head != len(r.tokens)]
            self.assertEqual(exceptions, [] if name == "opened" else ["bars", "bar", "bars"])
            for arm in saved["pins"]:
                voters = [m[f"{arm}-{seed}"]["addresses"] for seed in heads.learn.SEEDS]
                votes = [heads.observer_model.majority(v) for v in zip(*voters, strict=True)]
                self.assertEqual(votes, m[arm]["addresses"])
                self.assertEqual(m[arm]["head"]["right"], sum(a == b for a, b in zip(votes, labels, strict=True)))
                for parity in group["parity"][arm].values():
                    self.assertEqual(parity["calls"], len(mentions))
                    self.assertLess(parity["retries"], len(mentions))
